# FitCoach integrado

FitCoach es la evolución de FitLog. Combina autenticación, rutinas manuales, rutinas generadas a partir de una API externa, registro de entrenamientos, seguimiento de progreso, consulta nutricional y persistencia en Supabase mediante PostgreSQL.

## Enlace de producción

La aplicación se encuentra desplegada públicamente en Vercel:

```text
https://fit-coach-puce.vercel.app
```

## Repositorio

Código fuente disponible en GitHub:

```text
https://github.com/soy-shaz/FitCoach
```

## Problema que resuelve

Muchas personas desean entrenar, pero no cuentan con una herramienta que les permita generar rutinas compatibles con su objetivo, el tiempo disponible y el equipo que tienen, además de registrar sus entrenamientos y visualizar su progreso en un solo lugar.

FitCoach centraliza estas tareas en una única aplicación web utilizando información proveniente de APIs externas y almacenamiento persistente mediante PostgreSQL en Supabase.

## Usuario objetivo

- Personas que entrenan en gimnasio o en casa.
- Usuarios que desean planificar sus rutinas.
- Personas que quieren registrar sus entrenamientos y medir su progreso.
- Usuarios interesados en consultar información nutricional de los alimentos.

## APIs utilizadas

FitCoach utiliza dos APIs externas.

### 1. wger API

Se utiliza para consultar ejercicios disponibles según el grupo muscular y el equipo seleccionado por el usuario.

Endpoint utilizado:

```text
GET https://wger.de/api/v2/exerciseinfo/
```

FitCoach obtiene información de ejercicios, músculos, equipo y descripciones. La aplicación procesa la respuesta y genera una propuesta de rutina compatible con los criterios seleccionados por el usuario.

### 2. USDA FoodData Central

Se utiliza para consultar información nutricional de distintos alimentos.

Endpoint utilizado:

```text
GET https://api.nal.usda.gov/fdc/v1/foods/search
```

La aplicación permite buscar alimentos y mostrar información nutricional disponible mediante la API de USDA.

## Flujo de datos

1. El usuario crea una cuenta o inicia sesión.
2. Selecciona objetivo, grupo muscular, equipo y duración.
3. FitCoach consulta la API de wger.
4. La respuesta JSON es validada y procesada.
5. La aplicación genera una propuesta de rutina.
6. El usuario puede guardar la rutina.
7. La información se almacena en PostgreSQL mediante Supabase.
8. Posteriormente, el usuario registra sus entrenamientos.
9. El módulo de progreso consulta la base de datos y presenta la evolución del usuario.
10. La sección de nutrición consulta la API de USDA para mostrar información alimentaria.

## Funciones principales

- Registro de usuario.
- Inicio y cierre de sesión.
- Contraseñas almacenadas mediante hash.
- Dashboard personal.
- Generación de rutinas mediante wger.
- Creación manual de rutinas.
- Ciclos Normal, Descarga y Recarga.
- Edición y eliminación de rutinas.
- Registro de peso, repeticiones, duración y notas.
- Progreso por ejercicio y rango de fechas.
- Consulta nutricional mediante USDA FoodData Central.
- Persistencia de información por usuario en Supabase.
- Despliegue público mediante Vercel.

## Tecnologías utilizadas

### Frontend

- HTML
- CSS
- JavaScript

### Backend

- Python
- Flask

### Base de datos

- Supabase
- PostgreSQL
- psycopg

### APIs externas

- wger API
- USDA FoodData Central

### Producción y DevOps

- Git
- GitHub
- Vercel
- Variables de entorno

## Base de datos con Supabase

FitCoach utiliza PostgreSQL alojado en Supabase para almacenar información persistente de los usuarios.

Se utilizan las siguientes tablas:

- `users`
- `workouts`
- `workout_exercises`
- `training_logs`

### Tabla `users`

Almacena:

- identificador del usuario;
- nombre;
- correo electrónico;
- hash de contraseña;
- fecha de creación.

### Tabla `workouts`

Almacena las rutinas creadas o generadas por cada usuario.

### Tabla `workout_exercises`

Almacena los ejercicios asociados a cada rutina.

### Tabla `training_logs`

Almacena los entrenamientos ejecutados por el usuario, incluyendo peso, repeticiones, duración, fecha y notas.

Las relaciones entre tablas permiten mantener separados los datos de cada usuario.

## Conexión con Supabase

La aplicación se conecta a PostgreSQL mediante `psycopg`.

La cadena de conexión no está escrita directamente en el código. Se obtiene mediante una variable de entorno.

Ejemplo:

```text
DATABASE_URL=postgresql://usuario:contraseña@servidor:puerto/postgres
```

El valor real de la conexión no se almacena en GitHub.

## Variables de entorno

El proyecto utiliza variables de entorno para evitar incluir credenciales o datos sensibles directamente en el código.

El archivo `.env.example` documenta las variables necesarias sin incluir valores privados.

Ejemplo:

```env
SECRET_KEY=cambie-esta-clave-por-una-cadena-larga-y-privada
DATABASE_URL=postgresql://usuario:contraseña@servidor:puerto/postgres
USDA_API_KEY=DEMO_KEY
```

El archivo `.env` se encuentra excluido del repositorio mediante `.gitignore`.

En producción, estas variables se configuran directamente en Vercel.

## Buenas prácticas de DevOps aplicadas

El proyecto implementa varias prácticas básicas de DevOps.

### 1. Control de versiones con Git y GitHub

Todo el código fuente se administra mediante Git y se mantiene en un repositorio de GitHub.

### 2. Commits controlados

Los cambios del proyecto se registran mediante commits descriptivos para mantener trazabilidad de las modificaciones.

### 3. Separación entre desarrollo y producción

Durante el desarrollo, la aplicación puede ejecutarse localmente.

En producción, el proyecto utiliza:

- Vercel para desplegar la aplicación.
- Supabase para la base de datos PostgreSQL.

### 4. Dependencias documentadas

Las dependencias necesarias están declaradas en:

```text
requirements.txt
```

### 5. Variables de entorno

Las credenciales se mantienen fuera del código y se configuran mediante variables de entorno.

### 6. Repositorio conectado con Vercel

Vercel utiliza el repositorio de GitHub como fuente del proyecto y ejecuta el despliegue desde la rama principal.

## Buenas prácticas de SecOps aplicadas

### 1. Credenciales fuera del repositorio

El archivo `.env` no se encuentra versionado.

### 2. Uso de `.env.example`

El repositorio incluye únicamente los nombres de las variables requeridas, sin exponer valores reales.

### 3. Contraseñas protegidas

Las contraseñas de los usuarios no se almacenan en texto plano.

FitCoach utiliza las funciones de seguridad de Werkzeug:

```python
generate_password_hash()
check_password_hash()
```

La base de datos almacena únicamente el hash de la contraseña.

### 4. Validación de entradas

El registro de usuarios valida datos como:

- nombre;
- correo;
- contraseña;
- confirmación de contraseña.

Los registros de entrenamiento también validan valores como peso, repeticiones y duración.

### 5. Manejo básico de errores

La aplicación controla errores al consumir APIs externas y muestra mensajes comprensibles al usuario cuando una solicitud no puede completarse.

### 6. Cookies de sesión

Flask utiliza configuración básica de seguridad para las sesiones:

```text
SESSION_COOKIE_HTTPONLY=True
SESSION_COOKIE_SAMESITE=Lax
```

### 7. Variables sensibles en Vercel

Las credenciales utilizadas en producción se configuran directamente mediante las Environment Variables de Vercel y no forman parte del repositorio público.

## Instalación local

En PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Luego se deben completar en `.env` las variables necesarias.

Ejemplo:

```env
SECRET_KEY=una-clave-local-segura
DATABASE_URL=conexion-postgresql
USDA_API_KEY=DEMO_KEY
```

Ejecutar:

```powershell
python main.py
```

Abrir:

```text
http://127.0.0.1:5000
```

## Arquitectura

```text
                         Usuario
                            |
                            v
                 HTML + CSS + JavaScript
                            |
                            v
                       Flask
                     Backend API
                      /       \
                     /         \
                    v           v
              wger API       USDA API
                    \           /
                     \         /
                      v       v
                Procesamiento FitCoach
                         |
                         v
                    PostgreSQL
                     Supabase
                         |
                         v
                  Datos persistentes
```

En producción:

```text
GitHub
   |
   v
Vercel
   |
   v
Aplicación Flask
   |
   |---------------------|
   v                     v
APIs externas        Supabase
wger + USDA          PostgreSQL
```

## Evidencia funcional

Para demostrar el funcionamiento del proyecto se puede realizar el siguiente flujo:

1. Abrir la aplicación desplegada en Vercel.
2. Crear una nueva cuenta.
3. Verificar que el usuario aparezca en Supabase.
4. Iniciar sesión.
5. Generar una rutina utilizando wger.
6. Guardar la rutina.
7. Verificar la información almacenada en Supabase.
8. Crear una rutina manual.
9. Registrar un entrenamiento.
10. Abrir la sección de progreso.
11. Recargar la aplicación y demostrar persistencia.
12. Consultar un alimento mediante USDA.
13. Mostrar las variables configuradas en Vercel sin revelar sus valores.
14. Mostrar `.env.example`.
15. Mostrar `.gitignore`.
16. Mostrar las tablas existentes en Supabase.

## Evidencia de producción

Aplicación pública:

```text
https://fit-coach-puce.vercel.app
```

La aplicación fue desplegada en Vercel desde el repositorio de GitHub y se encuentra conectada a la base de datos PostgreSQL alojada en Supabase.

## Nota académica

FitCoach es un prototipo académico desarrollado para el curso de Programación Web.

Su objetivo es demostrar integración de frontend, backend, APIs externas, persistencia de datos, autenticación, DevOps, SecOps y despliegue en producción.

No reemplaza asesoría profesional médica, nutricional o de entrenamiento.