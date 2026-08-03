# FitCoach integrado

FitCoach es la evolución de FitLog. Combina autenticación, rutinas manuales,
rutinas generadas a partir de una API externa, registro de entrenamientos,
seguimiento de progreso, consulta nutricional y persistencia en SQLite.

## Funciones

- Registro de usuario.
- Inicio y cierre de sesión.
- Contraseñas almacenadas como hash.
- Dashboard personal.
- Generación de rutinas mediante wger.
- Creación manual de rutinas.
- Ciclos Normal, Descarga y Recarga.
- Edición y eliminación de rutinas manuales.
- Registro de peso, repeticiones, duración y notas.
- Progreso por ejercicio y rango de fechas.
- Consulta nutricional mediante USDA FoodData Central.
- Datos separados por usuario en SQLite.

## APIs utilizadas

### wger

```text
GET https://wger.de/api/v2/exerciseinfo/
```

FitCoach obtiene ejercicios, músculos, equipo y descripciones. La aplicación
filtra los datos y construye una propuesta compatible con los criterios del
usuario.

### USDA FoodData Central

```text
GET https://api.nal.usda.gov/fdc/v1/foods/search
```

Permite buscar alimentos y mostrar nutrientes disponibles.

## Base de datos

SQLite crea:

```text
instance/fitcoach.db
```

Tablas:

- `users`
- `workouts`
- `workout_exercises`
- `training_logs`

## Instalación

En PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python main.py
```

Abrir:

```text
http://127.0.0.1:5000
```

## Reiniciar la base de datos

Durante esta etapa académica, si cambia el esquema y todavía no hay datos
importantes:

1. Detener Flask con `Ctrl + C`.
2. Eliminar `instance/fitcoach.db`.
3. Ejecutar nuevamente `python main.py`.

La aplicación recreará las tablas automáticamente.

## Evidencia para la actividad

1. Crear una cuenta.
2. Iniciar sesión.
3. Generar una rutina con wger.
4. Mostrar el JSON en `/api/exercises?muscle=chest`.
5. Guardar la rutina.
6. Crear una rutina manual.
7. Registrar un entrenamiento.
8. Abrir la sección de progreso.
9. Recargar y demostrar persistencia en SQLite.
10. Consultar un alimento con USDA.
11. Mostrar `.env.example` y `.gitignore`.

## Arquitectura

```text
Usuario
   |
   v
HTML + CSS + JavaScript
   |
   v
Backend Flask
   |------------------------------|
   v                              v
wger API                    USDA FoodData Central
   |
   v
Procesamiento de FitCoach
   |
   v
SQLite
```

## Nota

Es un prototipo académico. No reemplaza asesoría profesional médica,
nutricional o de entrenamiento.
