# FitCoach integrado

FitCoach es la evolución de FitLog. Combina autenticación, rutinas manuales,
rutinas generadas a partir de APIs externas, registro de entrenamientos,
seguimiento de progreso, consulta nutricional y persistencia en PostgreSQL mediante Supabase.

## Problema que resuelve

Muchas personas desean entrenar, pero no cuentan con una herramienta que les permita generar rutinas compatibles con su objetivo, el tiempo disponible y el equipo que tienen, además de registrar sus entrenamientos y visualizar su progreso en un solo lugar.

FitCoach centraliza estas tareas en una única aplicación web utilizando información proveniente de APIs externas y almacenamiento persistente mediante PostgreSQL alojado en Supabase.

## Usuario objetivo

- Personas que entrenan en gimnasio o en casa.
- Usuarios que desean planificar sus rutinas.
- Personas que quieren registrar sus entrenamientos y medir su progreso.
- Usuarios interesados en consultar información nutricional de los alimentos.

## APIs utilizadas

FitCoach utiliza dos APIs externas:

### 1. wger API

Se utiliza para consultar ejercicios disponibles según el grupo muscular y el equipo seleccionado por el usuario.

Endpoint utilizado:

```text
GET https://wger.de/api/v2/exerciseinfo/
```

### 2. USDA FoodData Central

Se utiliza para consultar información nutricional de distintos alimentos.

Endpoint utilizado:

```text
GET https://api.nal.usda.gov/fdc/v1/foods/search
```

## Flujo de datos

1. El usuario crea una cuenta o inicia sesión.
2. Selecciona objetivo, grupo muscular, equipo y duración.
3. FitCoach consulta la API de wger.
4. La respuesta JSON es validada y procesada.
5. La aplicación genera una propuesta de rutina.
6. El usuario puede guardar la rutina en PostgreSQL mediante Supabase.
7. Posteriormente registra sus entrenamientos.
8. El módulo de progreso consulta la información almacenada en Supabase y presenta la evolución del usuario.
9. La sección de nutrición consulta la API de USDA FoodData Central para mostrar información alimentaria.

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
- Persistencia de información mediante Supabase PostgreSQL.
- Datos separados por usuario.

## Integración con APIs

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

Permite buscar alimentos y mostrar los nutrientes disponibles.

## Base de datos

FitCoach utiliza PostgreSQL mediante Supabase para almacenar la información de forma persistente.

La conexión se realiza desde el backend Flask mediante `psycopg` y una cadena de conexión almacenada como variable de entorno. Las credenciales reales no se incluyen en el repositorio.

La base de datos contiene cuatro tablas principales:

- `users`: almacena los usuarios registrados, incluyendo el hash de sus contraseñas.
- `workouts`: almacena las rutinas creadas o generadas por cada usuario.
- `workout_exercises`: almacena los ejercicios asociados a cada rutina.
- `training_logs`: almacena los registros de entrenamiento y progreso.

Las tablas utilizan claves primarias y foráneas para mantener las relaciones entre usuarios, rutinas, ejercicios y registros de entrenamiento.

## Variables de entorno

El proyecto utiliza variables de entorno para evitar almacenar credenciales o información sensible directamente en el código.

El archivo `.env.example` documenta las variables necesarias sin incluir valores reales:

```env
SECRET_KEY=
USDA_API_KEY=
DATABASE_URL=
```

El archivo `.env` contiene los valores reales utilizados en el entorno local y está excluido del repositorio mediante `.gitignore`.

## Instalación local

En PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Completar las variables correspondientes en `.env` y ejecutar:

```powershell
python main.py
```

Abrir:

```text
http://127.0.0.1:5000
```

## Persistencia de datos

Los datos ya no dependen de una base de datos local.

PostgreSQL se encuentra alojado en Supabase, por lo que los usuarios, rutinas y registros permanecen almacenados independientemente de la ejecución local de Flask.

Esto permite utilizar la misma base de datos desde un ambiente de producción.

## Buenas prácticas de DevOps

El proyecto aplica las siguientes prácticas:

- Uso de Git y GitHub para control de versiones.
- Commits descriptivos para documentar cambios relevantes.
- Dependencias declaradas en `requirements.txt`.
- Uso de `.env.example` para documentar las variables requeridas.
- Separación de credenciales mediante variables de entorno.
- Exclusión de `.env` mediante `.gitignore`.
- Separación entre código, servicios, templates y archivos estáticos.
- Documentación de instalación y ejecución mediante este `README.md`.
- Base de datos externa preparada para un ambiente de producción.

## Buenas prácticas de SecOps

FitCoach aplica medidas básicas de seguridad:

- Las credenciales reales no se almacenan en GitHub.
- La conexión a PostgreSQL se configura mediante `DATABASE_URL`.
- La API key de USDA se administra mediante una variable de entorno.
- `SECRET_KEY` se administra mediante una variable de entorno.
- Las contraseñas de los usuarios se almacenan mediante hash y no como texto plano.
- Las consultas a la base de datos utilizan parámetros en lugar de concatenar directamente entradas del usuario.
- Las sesiones utilizan cookies `HttpOnly`.
- Los datos se encuentran asociados al usuario autenticado.
- Se realizan validaciones básicas sobre las entradas recibidas.
- Los mensajes mostrados al usuario evitan exponer detalles internos innecesarios.

## Evidencia para la actividad

Para demostrar el funcionamiento del proyecto:

1. Mostrar el repositorio en GitHub.
2. Mostrar `.gitignore` y verificar que `.env` no se encuentra versionado.
3. Mostrar `.env.example` sin revelar credenciales reales.
4. Crear una cuenta desde FitCoach.
5. Comprobar la creación del usuario en la tabla `users` de Supabase.
6. Iniciar sesión.
7. Generar una rutina utilizando la API de wger.
8. Guardar la rutina.
9. Comprobar la información almacenada en Supabase.
10. Crear una rutina manual.
11. Registrar un entrenamiento.
12. Abrir la sección de progreso.
13. Recargar la aplicación y demostrar la persistencia de la información.
14. Consultar un alimento mediante USDA FoodData Central.
15. Mostrar el despliegue público de la aplicación.

## Arquitectura

```text
                         +----------------------+
                         |       Usuario        |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         | HTML + CSS + JS       |
                         | Frontend FitCoach     |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         |    Backend Flask     |
                         +----+-------------+---+
                              |             |
                +-------------+             +----------------+
                |                                            |
                v                                            v
        +---------------+                          +--------------------+
        |   wger API    |                          | USDA FoodData      |
        |   Ejercicios  |                          | Central API        |
        +---------------+                          +--------------------+
                |                                            |
                +-------------------+------------------------+
                                    |
                                    v
                         +----------------------+
                         | Procesamiento        |
                         |     FitCoach         |
                         +----------+-----------+
                                    |
                                    v
                         +----------------------+
                         | Supabase PostgreSQL  |
                         | Persistencia de datos|
                         +----------------------+
```

## Tecnologías utilizadas

- Python
- Flask
- HTML
- CSS
- JavaScript
- PostgreSQL
- Supabase
- psycopg
- python-dotenv
- requests
- Git
- GitHub

## Despliegue en producción

La aplicación será desplegada en Vercel y utilizará Supabase PostgreSQL como servicio externo de base de datos.

Las variables sensibles necesarias para producción se configurarán directamente en el entorno de Vercel y no serán almacenadas en el repositorio.

### Enlace de producción

El enlace público de Vercel se agregará en esta sección una vez completado el despliegue.

## Nota

FitCoach es un prototipo académico desarrollado con fines educativos. La información presentada por la aplicación no reemplaza asesoría profesional médica, nutricional o de entrenamiento.