from __future__ import annotations

import os
from functools import wraps
from typing import Any, Callable

import psycopg
from psycopg.errors import UniqueViolation
from psycopg.rows import dict_row
from dotenv import load_dotenv
from flask import (
    Flask,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from services.exercise_service import ExerciseAPIError, get_exercises
from services.nutrition_service import NutritionAPIError, search_foods


# ============================================================
# CONFIGURACIÓN
# ============================================================

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

app = Flask(__name__)

app.config.update(
    SECRET_KEY=os.getenv("SECRET_KEY", "fitcoach-dev-key-change-me"),
    JSON_SORT_KEYS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)


# ============================================================
# BASE DE DATOS - SUPABASE / POSTGRESQL
# ============================================================

def get_db() -> psycopg.Connection:
    """
    Abre una conexión a PostgreSQL/Supabase para la solicitud actual.

    DATABASE_URL debe estar configurada en .env localmente
    y posteriormente como variable de entorno en Vercel.
    """
    if "db" not in g:
        if not DATABASE_URL:
            raise RuntimeError(
                "DATABASE_URL no está configurada. "
                "Agregue la conexión de Supabase al archivo .env."
            )

        g.db = psycopg.connect(
            DATABASE_URL,
            row_factory=dict_row,
        )

    return g.db


@app.teardown_appcontext
def close_db(_exception: BaseException | None = None) -> None:
    database = g.pop("db", None)

    if database is not None:
        database.close()


# ============================================================
# AUTENTICACIÓN
# ============================================================

def login_required(view: Callable[..., Any]) -> Callable[..., Any]:
    @wraps(view)
    def wrapped_view(*args: Any, **kwargs: Any):
        if "user_id" not in session:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Debe iniciar sesión."}), 401

            return redirect(url_for("login_page"))

        return view(*args, **kwargs)

    return wrapped_view


@app.context_processor
def inject_user():
    return {
        "current_user_name": session.get("user_name"),
        "current_user_email": session.get("user_email"),
    }


# ============================================================
# PÁGINAS
# ============================================================

@app.get("/")
def landing():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("landing.html")


@app.get("/register")
def register_page():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("register.html")


@app.get("/login")
def login_page():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.get("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard.html")


# ============================================================
# REGISTRO
# ============================================================

@app.post("/api/register")
def register():
    payload = request.get_json(silent=True) or {}

    name = str(payload.get("name", "")).strip()
    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))
    confirm_password = str(payload.get("confirm_password", ""))

    if len(name) < 2:
        return jsonify(
            {"error": "El nombre debe tener al menos 2 caracteres."}
        ), 400

    if "@" not in email or "." not in email:
        return jsonify(
            {"error": "Ingrese un correo válido."}
        ), 400

    if len(password) < 6:
        return jsonify(
            {"error": "La contraseña debe tener al menos 6 caracteres."}
        ), 400

    if password != confirm_password:
        return jsonify(
            {"error": "Las contraseñas no coinciden."}
        ), 400

    database = get_db()

    try:
        cursor = database.execute(
            """
            INSERT INTO users (name, email, password_hash)
            VALUES (%s, %s, %s)
            RETURNING id
            """,
            (
                name,
                email,
                generate_password_hash(password),
            ),
        )

        new_user = cursor.fetchone()
        database.commit()

    except UniqueViolation:
        database.rollback()

        return jsonify(
            {"error": "Ya existe una cuenta con ese correo."}
        ), 409

    except psycopg.Error:
        database.rollback()

        return jsonify(
            {"error": "No se pudo crear la cuenta."}
        ), 500

    session.clear()
    session["user_id"] = new_user["id"]
    session["user_name"] = name
    session["user_email"] = email

    return jsonify(
        {
            "message": "Cuenta creada correctamente.",
            "redirect": "/dashboard",
        }
    ), 201


# ============================================================
# LOGIN
# ============================================================

@app.post("/api/login")
def login():
    payload = request.get_json(silent=True) or {}

    email = str(payload.get("email", "")).strip().lower()
    password = str(payload.get("password", ""))

    try:
        user = get_db().execute(
            """
            SELECT id, name, email, password_hash
            FROM users
            WHERE email = %s
            """,
            (email,),
        ).fetchone()

    except psycopg.Error:
        return jsonify(
            {"error": "No se pudo consultar la cuenta."}
        ), 500

    if user is None or not check_password_hash(
        user["password_hash"],
        password,
    ):
        return jsonify(
            {"error": "Correo o contraseña incorrectos."}
        ), 401

    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    session["user_email"] = user["email"]

    return jsonify(
        {
            "message": "Sesión iniciada.",
            "redirect": "/dashboard",
        }
    )


@app.post("/api/logout")
@login_required
def logout():
    session.clear()

    return jsonify(
        {
            "message": "Sesión cerrada.",
            "redirect": "/",
        }
    )


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/api/health")
def health():
    database_status = "connected"

    try:
        get_db().execute("SELECT 1").fetchone()

    except Exception:
        database_status = "error"

    return jsonify(
        {
            "status": "ok",
            "application": "FitCoach",
            "database": "Supabase PostgreSQL",
            "database_status": database_status,
            "authenticated": "user_id" in session,
        }
    )


# ============================================================
# DASHBOARD
# ============================================================

@app.get("/api/dashboard")
@login_required
def dashboard_data():
    user_id = session["user_id"]
    database = get_db()

    try:
        workout_count = database.execute(
            """
            SELECT COUNT(*) AS total
            FROM workouts
            WHERE user_id = %s
            """,
            (user_id,),
        ).fetchone()["total"]

        log_summary = database.execute(
            """
            SELECT
                COUNT(*) AS total_logs,
                COALESCE(SUM(duration_minutes), 0) AS total_minutes,
                COALESCE(MAX(weight_kg), 0) AS max_weight,
                COUNT(DISTINCT exercise_name) AS different_exercises
            FROM training_logs
            WHERE user_id = %s
            """,
            (user_id,),
        ).fetchone()

        recent_workouts = database.execute(
            """
            SELECT
                id,
                name,
                day_label,
                goal,
                muscle,
                duration_minutes,
                cycle,
                source,
                created_at
            FROM workouts
            WHERE user_id = %s
            ORDER BY id DESC
            LIMIT 3
            """,
            (user_id,),
        ).fetchall()

    except psycopg.Error:
        return jsonify(
            {"error": "No se pudo cargar el dashboard."}
        ), 500

    return jsonify(
        {
            "user": {
                "name": session["user_name"],
                "email": session["user_email"],
            },
            "stats": {
                "workouts": workout_count,
                "training_logs": log_summary["total_logs"],
                "minutes": log_summary["total_minutes"],
                "max_weight": log_summary["max_weight"],
                "different_exercises": log_summary["different_exercises"],
            },
            "recent_workouts": [
                dict(row)
                for row in recent_workouts
            ],
        }
    )


# ============================================================
# API EXTERNA DE EJERCICIOS
# ============================================================

@app.get("/api/exercises")
@login_required
def exercises():
    muscle = request.args.get("muscle", "").strip()
    equipment = request.args.get("equipment", "").strip()

    if not muscle:
        return jsonify(
            {"error": "Debe indicar un grupo muscular."}
        ), 400

    try:
        result = get_exercises(
            muscle=muscle,
            equipment=equipment,
        )

        return jsonify(
            {
                "count": len(result),
                "results": result,
            }
        )

    except ExerciseAPIError as exc:
        return jsonify(
            {"error": str(exc)}
        ), 502


# ============================================================
# API EXTERNA DE NUTRICIÓN
# ============================================================

@app.get("/api/nutrition")
@login_required
def nutrition():
    query = request.args.get("query", "").strip()

    if len(query) < 2:
        return jsonify(
            {"error": "Escriba al menos dos caracteres."}
        ), 400

    try:
        result = search_foods(query)

        return jsonify(
            {
                "count": len(result),
                "results": result,
            }
        )

    except NutritionAPIError as exc:
        return jsonify(
            {"error": str(exc)}
        ), 502


# ============================================================
# VALIDACIÓN DE RUTINAS
# ============================================================

def validate_workout_payload(
    payload: dict[str, Any],
) -> tuple[dict[str, Any] | None, str | None]:

    name = str(payload.get("name", "")).strip()
    day_label = str(payload.get("day_label", "Día 1")).strip()
    goal = str(payload.get("goal", "Personalizado")).strip()
    muscle = str(payload.get("muscle", "")).strip()
    equipment = str(payload.get("equipment", "")).strip()
    cycle = str(payload.get("cycle", "Normal")).strip()
    source = str(payload.get("source", "manual")).strip()

    exercises_list = payload.get("exercises", [])

    try:
        duration_minutes = int(
            payload.get("duration_minutes", 45)
        )

    except (TypeError, ValueError):
        return None, "La duración debe ser un número entero."

    if not name:
        return None, "Debe indicar un nombre para la rutina."

    if cycle not in {
        "Normal",
        "Descarga",
        "Recarga",
    }:
        return None, "El tipo de ciclo no es válido."

    if source not in {
        "manual",
        "api",
    }:
        return None, "La fuente de la rutina no es válida."

    if duration_minutes <= 0 or duration_minutes > 240:
        return (
            None,
            "La duración debe estar entre 1 y 240 minutos.",
        )

    if (
        not isinstance(exercises_list, list)
        or not exercises_list
    ):
        return None, "Debe incluir al menos un ejercicio."

    clean_exercises = []

    for position, exercise in enumerate(
        exercises_list,
        start=1,
    ):
        exercise_name = str(
            exercise.get("name", "")
        ).strip()

        if not exercise_name:
            return (
                None,
                f"El ejercicio {position} no tiene nombre.",
            )

        try:
            sets = int(exercise.get("sets", 3))
            rest_seconds = int(
                exercise.get("rest_seconds", 60)
            )

        except (TypeError, ValueError):
            return (
                None,
                f"Series o descanso inválidos en {exercise_name}.",
            )

        repetitions = str(
            exercise.get(
                "repetitions",
                "10-12",
            )
        ).strip()

        if sets <= 0 or sets > 20:
            return (
                None,
                f"Las series de {exercise_name} no son válidas.",
            )

        if rest_seconds < 0 or rest_seconds > 900:
            return (
                None,
                f"El descanso de {exercise_name} no es válido.",
            )

        clean_exercises.append(
            {
                "external_id": str(
                    exercise.get(
                        "external_id",
                        "",
                    )
                ),
                "name": exercise_name,
                "muscles": str(
                    exercise.get(
                        "muscles",
                        "",
                    )
                ),
                "equipment": str(
                    exercise.get(
                        "equipment",
                        "",
                    )
                ),
                "sets": sets,
                "repetitions": repetitions or "10-12",
                "rest_seconds": rest_seconds,
                "position": position,
            }
        )

    return (
        {
            "name": name,
            "day_label": day_label or "Día 1",
            "goal": goal or "Personalizado",
            "muscle": muscle,
            "equipment": equipment,
            "duration_minutes": duration_minutes,
            "cycle": cycle,
            "source": source,
            "exercises": clean_exercises,
        },
        None,
    )


# ============================================================
# CREAR RUTINA
# ============================================================

@app.post("/api/workouts")
@login_required
def create_workout():
    payload = request.get_json(silent=True) or {}

    clean, error = validate_workout_payload(payload)

    if error:
        return jsonify(
            {"error": error}
        ), 400

    database = get_db()

    try:
        cursor = database.execute(
            """
            INSERT INTO workouts
            (
                user_id,
                name,
                day_label,
                goal,
                muscle,
                equipment,
                duration_minutes,
                cycle,
                source
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s
            )
            RETURNING id
            """,
            (
                session["user_id"],
                clean["name"],
                clean["day_label"],
                clean["goal"],
                clean["muscle"],
                clean["equipment"],
                clean["duration_minutes"],
                clean["cycle"],
                clean["source"],
            ),
        )

        workout = cursor.fetchone()
        workout_id = workout["id"]

        for exercise in clean["exercises"]:
            database.execute(
                """
                INSERT INTO workout_exercises
                (
                    workout_id,
                    external_id,
                    name,
                    muscles,
                    equipment,
                    sets,
                    repetitions,
                    rest_seconds,
                    position
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s
                )
                """,
                (
                    workout_id,
                    exercise["external_id"],
                    exercise["name"],
                    exercise["muscles"],
                    exercise["equipment"],
                    exercise["sets"],
                    exercise["repetitions"],
                    exercise["rest_seconds"],
                    exercise["position"],
                ),
            )

        database.commit()

    except psycopg.Error:
        database.rollback()

        return jsonify(
            {
                "error":
                    "No se pudo guardar la rutina."
            }
        ), 500

    return jsonify(
        {
            "message":
                "Rutina guardada correctamente.",
            "id": workout_id,
        }
    ), 201


# ============================================================
# LISTAR RUTINAS
# ============================================================

@app.get("/api/workouts")
@login_required
def list_workouts():
    database = get_db()

    try:
        rows = database.execute(
            """
            SELECT
                id,
                name,
                day_label,
                goal,
                muscle,
                equipment,
                duration_minutes,
                cycle,
                source,
                created_at
            FROM workouts
            WHERE user_id = %s
            ORDER BY id DESC
            """,
            (
                session["user_id"],
            ),
        ).fetchall()

        results = []

        for row in rows:
            exercise_rows = database.execute(
                """
                SELECT
                    id,
                    external_id,
                    name,
                    muscles,
                    equipment,
                    sets,
                    repetitions,
                    rest_seconds,
                    position
                FROM workout_exercises
                WHERE workout_id = %s
                ORDER BY position
                """,
                (
                    row["id"],
                ),
            ).fetchall()

            results.append(
                {
                    **dict(row),
                    "exercises": [
                        dict(item)
                        for item in exercise_rows
                    ],
                }
            )

    except psycopg.Error:
        return jsonify(
            {"error": "No se pudieron cargar las rutinas."}
        ), 500

    return jsonify(
        {
            "count": len(results),
            "results": results,
        }
    )


# ============================================================
# ACTUALIZAR RUTINA
# ============================================================

@app.put("/api/workouts/<int:workout_id>")
@login_required
def update_workout(workout_id: int):
    database = get_db()

    existing = database.execute(
        """
        SELECT id
        FROM workouts
        WHERE id = %s
        AND user_id = %s
        """,
        (
            workout_id,
            session["user_id"],
        ),
    ).fetchone()

    if existing is None:
        return jsonify(
            {"error": "La rutina no existe."}
        ), 404

    payload = request.get_json(silent=True) or {}

    clean, error = validate_workout_payload(payload)

    if error:
        return jsonify(
            {"error": error}
        ), 400

    try:
        database.execute(
            """
            UPDATE workouts
            SET
                name = %s,
                day_label = %s,
                goal = %s,
                muscle = %s,
                equipment = %s,
                duration_minutes = %s,
                cycle = %s,
                source = %s
            WHERE id = %s
            AND user_id = %s
            """,
            (
                clean["name"],
                clean["day_label"],
                clean["goal"],
                clean["muscle"],
                clean["equipment"],
                clean["duration_minutes"],
                clean["cycle"],
                clean["source"],
                workout_id,
                session["user_id"],
            ),
        )

        database.execute(
            """
            DELETE FROM workout_exercises
            WHERE workout_id = %s
            """,
            (
                workout_id,
            ),
        )

        for exercise in clean["exercises"]:
            database.execute(
                """
                INSERT INTO workout_exercises
                (
                    workout_id,
                    external_id,
                    name,
                    muscles,
                    equipment,
                    sets,
                    repetitions,
                    rest_seconds,
                    position
                )
                VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s
                )
                """,
                (
                    workout_id,
                    exercise["external_id"],
                    exercise["name"],
                    exercise["muscles"],
                    exercise["equipment"],
                    exercise["sets"],
                    exercise["repetitions"],
                    exercise["rest_seconds"],
                    exercise["position"],
                ),
            )

        database.commit()

    except psycopg.Error:
        database.rollback()

        return jsonify(
            {
                "error":
                    "No se pudo actualizar la rutina."
            }
        ), 500

    return jsonify(
        {
            "message":
                "Rutina actualizada correctamente."
        }
    )


# ============================================================
# ELIMINAR RUTINA
# ============================================================

@app.delete("/api/workouts/<int:workout_id>")
@login_required
def delete_workout(workout_id: int):
    database = get_db()

    try:
        cursor = database.execute(
            """
            DELETE FROM workouts
            WHERE id = %s
            AND user_id = %s
            """,
            (
                workout_id,
                session["user_id"],
            ),
        )

        database.commit()

    except psycopg.Error:
        database.rollback()

        return jsonify(
            {"error": "No se pudo eliminar la rutina."}
        ), 500

    if cursor.rowcount == 0:
        return jsonify(
            {"error": "La rutina no existe."}
        ), 404

    return jsonify(
        {
            "message":
                "Rutina eliminada correctamente."
        }
    )


# ============================================================
# REGISTRAR ENTRENAMIENTO
# ============================================================

@app.post("/api/training-logs")
@login_required
def create_training_log():
    payload = request.get_json(silent=True) or {}

    workout_id = payload.get("workout_id")

    workout_name = str(
        payload.get(
            "workout_name",
            "",
        )
    ).strip()

    training_date = str(
        payload.get(
            "training_date",
            "",
        )
    ).strip()

    exercise_name = str(
        payload.get(
            "exercise_name",
            "",
        )
    ).strip()

    notes = str(
        payload.get(
            "notes",
            "",
        )
    ).strip()

    try:
        weight_kg = float(
            payload.get("weight_kg")
        )

        repetitions = int(
            payload.get("repetitions")
        )

        duration_minutes = int(
            payload.get(
                "duration_minutes",
                0,
            )
        )

    except (TypeError, ValueError):
        return jsonify(
            {
                "error":
                    "Peso, repeticiones o duración inválidos."
            }
        ), 400

    if (
        not workout_name
        or not training_date
        or not exercise_name
    ):
        return jsonify(
            {
                "error":
                    "Rutina, fecha y ejercicio son obligatorios."
            }
        ), 400

    if (
        weight_kg < 0
        or repetitions <= 0
        or duration_minutes < 0
    ):
        return jsonify(
            {
                "error":
                    "Los valores numéricos no son válidos."
            }
        ), 400

    database = get_db()

    if workout_id:
        row = database.execute(
            """
            SELECT id
            FROM workouts
            WHERE id = %s
            AND user_id = %s
            """,
            (
                workout_id,
                session["user_id"],
            ),
        ).fetchone()

        if row is None:
            return jsonify(
                {
                    "error":
                        "La rutina seleccionada no existe."
                }
            ), 404

    else:
        workout_id = None

    try:
        cursor = database.execute(
            """
            INSERT INTO training_logs
            (
                user_id,
                workout_id,
                workout_name,
                training_date,
                exercise_name,
                weight_kg,
                repetitions,
                duration_minutes,
                notes
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s
            )
            RETURNING id
            """,
            (
                session["user_id"],
                workout_id,
                workout_name,
                training_date,
                exercise_name,
                weight_kg,
                repetitions,
                duration_minutes,
                notes,
            ),
        )

        new_log = cursor.fetchone()

        database.commit()

    except psycopg.Error:
        database.rollback()

        return jsonify(
            {
                "error":
                    "No se pudo registrar el entrenamiento."
            }
        ), 500

    return jsonify(
        {
            "message":
                "Entrenamiento registrado correctamente.",
            "id": new_log["id"],
        }
    ), 201


# ============================================================
# LISTAR HISTORIAL
# ============================================================

@app.get("/api/training-logs")
@login_required
def list_training_logs():
    exercise = request.args.get(
        "exercise",
        "",
    ).strip()

    date_from = request.args.get(
        "from",
        "",
    ).strip()

    date_to = request.args.get(
        "to",
        "",
    ).strip()

    clauses = [
        "user_id = %s",
    ]

    params: list[Any] = [
        session["user_id"],
    ]

    if exercise:
        clauses.append(
            "LOWER(exercise_name) LIKE %s"
        )

        params.append(
            f"%{exercise.lower()}%"
        )

    if date_from:
        clauses.append(
            "training_date >= %s"
        )

        params.append(
            date_from
        )

    if date_to:
        clauses.append(
            "training_date <= %s"
        )

        params.append(
            date_to
        )

    try:
        rows = get_db().execute(
            f"""
            SELECT
                id,
                workout_id,
                workout_name,
                training_date,
                exercise_name,
                weight_kg,
                repetitions,
                duration_minutes,
                notes,
                created_at
            FROM training_logs
            WHERE {' AND '.join(clauses)}
            ORDER BY training_date ASC, id ASC
            """,
            params,
        ).fetchall()

    except psycopg.Error:
        return jsonify(
            {
                "error":
                    "No se pudo cargar el historial."
            }
        ), 500

    results = [
        dict(row)
        for row in rows
    ]

    weights = [
        float(row["weight_kg"])
        for row in rows
    ]

    summary = {
        "count": len(results),
        "initial_weight":
            weights[0]
            if weights
            else None,
        "current_weight":
            weights[-1]
            if weights
            else None,
        "difference":
            (
                weights[-1] - weights[0]
                if weights
                else None
            ),
        "max_weight":
            max(weights)
            if weights
            else None,
        "total_minutes":
            sum(
                int(row["duration_minutes"])
                for row in rows
            ),
    }

    return jsonify(
        {
            "summary": summary,
            "results": results,
        }
    )


# ============================================================
# ELIMINAR REGISTRO DE ENTRENAMIENTO
# ============================================================

@app.delete("/api/training-logs/<int:log_id>")
@login_required
def delete_training_log(log_id: int):
    database = get_db()

    try:
        cursor = database.execute(
            """
            DELETE FROM training_logs
            WHERE id = %s
            AND user_id = %s
            """,
            (
                log_id,
                session["user_id"],
            ),
        )

        database.commit()

    except psycopg.Error:
        database.rollback()

        return jsonify(
            {
                "error":
                    "No se pudo eliminar el registro."
            }
        ), 500

    if cursor.rowcount == 0:
        return jsonify(
            {
                "error":
                    "El registro no existe."
            }
        ), 404

    return jsonify(
        {
            "message":
                "Registro eliminado correctamente."
        }
    )


# ============================================================
# EJECUCIÓN LOCAL
# ============================================================

if __name__ == "__main__":
    app.run(debug=True)