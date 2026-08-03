from __future__ import annotations

import os
from typing import Any

import requests

USDA_SEARCH_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"
REQUEST_TIMEOUT = 15


class NutritionAPIError(RuntimeError):
    pass


def _nutrient_value(food: dict[str, Any], nutrient_names: set[str]) -> float | None:
    for nutrient in food.get("foodNutrients", []):
        name = str(nutrient.get("nutrientName", "")).lower()
        if name in nutrient_names:
            value = nutrient.get("value")
            try:
                return round(float(value), 2)
            except (TypeError, ValueError):
                return None
    return None


def search_foods(query: str) -> list[dict[str, Any]]:
    api_key = os.getenv("USDA_API_KEY", "DEMO_KEY")

    try:
        response = requests.get(
            USDA_SEARCH_URL,
            params={
                "api_key": api_key,
                "query": query,
                "pageSize": 8,
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        raise NutritionAPIError(
            "No fue posible conectarse con la API nutricional."
        ) from exc
    except ValueError as exc:
        raise NutritionAPIError(
            "La API nutricional devolvió una respuesta inválida."
        ) from exc

    foods = payload.get("foods")
    if not isinstance(foods, list) or not foods:
        raise NutritionAPIError("No se encontraron alimentos con ese nombre.")

    results = []
    for food in foods:
        results.append(
            {
                "fdc_id": food.get("fdcId"),
                "description": food.get("description", "Alimento sin descripción"),
                "brand": food.get("brandOwner") or food.get("brandName") or "",
                "data_type": food.get("dataType", ""),
                "calories_kcal": _nutrient_value(
                    food,
                    {
                        "energy",
                        "energy (atwater general factors)",
                        "energy (atwater specific factors)",
                    },
                ),
                "protein_g": _nutrient_value(food, {"protein"}),
                "carbohydrates_g": _nutrient_value(
                    food, {"carbohydrate, by difference"}
                ),
                "fat_g": _nutrient_value(food, {"total lipid (fat)"}),
                "serving_size": food.get("servingSize"),
                "serving_unit": food.get("servingSizeUnit"),
            }
        )

    return results
