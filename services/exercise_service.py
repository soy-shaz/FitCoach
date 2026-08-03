from __future__ import annotations

import html
import re
from typing import Any

import requests

WGER_EXERCISE_INFO_URL = "https://wger.de/api/v2/exerciseinfo/"
REQUEST_TIMEOUT = 15

MUSCLE_ALIASES = {
    "chest": {"chest", "pectoralis major", "pectoralis minor"},
    "back": {"back", "latissimus dorsi", "trapezius", "erector spinae"},
    "legs": {"legs", "quadriceps", "hamstrings", "calves", "gluteus maximus"},
    "shoulders": {"shoulders", "deltoid"},
    "arms": {"arms", "biceps brachii", "triceps brachii", "brachialis"},
    "abs": {"abs", "rectus abdominis", "obliquus externus abdominis"},
}

EQUIPMENT_ALIASES = {
    "bodyweight": {"none (bodyweight exercise)", "bodyweight", "none"},
    "dumbbell": {"dumbbell"},
    "barbell": {"barbell"},
    "machine": {"machine", "cable"},
    "kettlebell": {"kettlebell"},
    "bench": {"bench"},
}


class ExerciseAPIError(RuntimeError):
    pass


def _clean_html(value: str | None) -> str:
    if not value:
        return ""
    text = re.sub(r"<[^>]+>", " ", value)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _translation_name(item: dict[str, Any]) -> tuple[str, str]:
    translations = item.get("translations") or []

    preferred = next(
        (
            translation
            for translation in translations
            if translation.get("language") in {2, 4}
            and translation.get("name")
        ),
        None,
    )
    if preferred is None:
        preferred = next(
            (translation for translation in translations if translation.get("name")),
            {},
        )

    return (
        str(preferred.get("name", "")).strip(),
        _clean_html(preferred.get("description")),
    )


def _names(items: list[dict[str, Any]] | None) -> list[str]:
    return [
        str(item.get("name", "")).strip()
        for item in (items or [])
        if item.get("name")
    ]


def _matches_muscle(muscle: str, muscle_names: list[str]) -> bool:
    expected = MUSCLE_ALIASES.get(muscle.lower(), {muscle.lower()})
    normalized = {name.lower() for name in muscle_names}
    return any(
        expected_name in actual_name or actual_name in expected_name
        for expected_name in expected
        for actual_name in normalized
    )


def _matches_equipment(equipment: str, equipment_names: list[str]) -> bool:
    if not equipment:
        return True

    expected = EQUIPMENT_ALIASES.get(equipment.lower(), {equipment.lower()})
    normalized = {name.lower() for name in equipment_names}

    return any(
        expected_name in actual_name or actual_name in expected_name
        for expected_name in expected
        for actual_name in normalized
    )


def get_exercises(muscle: str, equipment: str = "") -> list[dict[str, Any]]:
    """
    Retrieve exercises from wger and filter them locally.

    The public API supplies the exercise catalogue. FitCoach applies its own
    compatibility filters and does not claim to rank clinical effectiveness.
    """
    try:
        response = requests.get(
            WGER_EXERCISE_INFO_URL,
            params={"limit": 200, "offset": 0},
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise ExerciseAPIError(
            "No fue posible conectarse con la API de ejercicios."
        ) from exc
    except ValueError as exc:
        raise ExerciseAPIError(
            "La API de ejercicios devolvió una respuesta inválida."
        ) from exc

    raw_results = payload.get("results")
    if not isinstance(raw_results, list):
        raise ExerciseAPIError("La respuesta de ejercicios está incompleta.")

    filtered: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    for item in raw_results:
        name, description = _translation_name(item)
        if not name:
            continue

        muscle_names = _names(item.get("muscles")) + _names(
            item.get("muscles_secondary")
        )
        equipment_names = _names(item.get("equipment"))

        if not _matches_muscle(muscle, muscle_names):
            continue
        if not _matches_equipment(equipment, equipment_names):
            continue

        normalized_name = name.casefold()
        if normalized_name in seen_names:
            continue
        seen_names.add(normalized_name)

        images = item.get("images") or []
        image_url = next(
            (
                image.get("image")
                for image in images
                if image.get("image")
            ),
            None,
        )

        filtered.append(
            {
                "external_id": item.get("id"),
                "name": name,
                "description": description or "Descripción no disponible.",
                "muscles": muscle_names,
                "equipment": equipment_names or ["Sin equipo"],
                "image": image_url,
            }
        )

    if not filtered:
        raise ExerciseAPIError(
            "No se encontraron ejercicios compatibles con esos filtros."
        )

    return filtered[:20]
