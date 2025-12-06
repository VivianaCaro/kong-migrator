# kong-migrator

Scripts Python para replicar la configuración completa de Kong (servicios, rutas y plugins) de un host a otro.

## Descripción

Este proyecto contiene scripts Python para extraer y replicar la configuración completa de Kong:

1. **extract_configuration.py**: Extrae toda la configuración de servicios que tienen un host específico, incluyendo:
   - Configuración completa de cada servicio
   - Todas las rutas asociadas a cada servicio
   - Todos los plugins asociados a servicios y rutas
   - Guarda todo en un archivo JSON estructurado
   - Opciones para filtrar por paths y limitar cantidad de servicios
   - Muestra JSON completo por consola si el límite es menor a 5

2. **apply_configuration.py**: Replica toda la configuración extraída en otro host de Kong:
   - Crea los servicios con su configuración completa (reemplazando el host)
   - Crea todas las rutas asociadas
   - Crea todos los plugins de servicios y rutas
   - Reemplaza automáticamente el host antiguo por el nuevo en todas las configuraciones

## Configuración

Los scripts requieren las siguientes variables de entorno. El proyecto incluye archivos de ejemplo (`localenv.*.example`) que debes copiar y configurar con tus valores.

### Variables de entorno requeridas

- `KONG_ADMIN_URL`: URL del Admin API de Kong
- `TARGET_HOST`: Host origen que se buscará en los servicios (para extract_configuration.py)
- `OLD_HOST`: Host origen que se reemplazará (para apply_configuration.py)
- `NEW_HOST`: Host destino al que se replicarán las configuraciones (para apply_configuration.py)
- `OUTPUT_FILE`: Archivo de salida para la configuración (opcional, por defecto: `kong_configuration.json`)

### Configuración en Linux/macOS

1. Copia el archivo de ejemplo:
```bash
cp localenv.sh.example localenv.sh
```

2. Edita `localenv.sh` con tus valores:
```bash
nano localenv.sh  # o usa tu editor preferido
```

3. Los scripts Python cargarán automáticamente las variables desde `localenv.sh` si existe.

**Nota**: El archivo `localenv.sh` está en `.gitignore` y no se subirá al repositorio.

### Configuración en Windows

#### PowerShell

1. Copia el archivo de ejemplo:
```powershell
Copy-Item localenv.ps1.example localenv.ps1
```

2. Edita `localenv.ps1` con tus valores:
```powershell
notepad localenv.ps1  # o usa tu editor preferido
```

3. Los scripts Python cargarán automáticamente las variables desde `localenv.ps1` si existe.

#### CMD (Command Prompt)

1. Copia el archivo de ejemplo:
```cmd
copy localenv.bat.example localenv.bat
```

2. Edita `localenv.bat` con tus valores:
```cmd
notepad localenv.bat  REM o usa tu editor preferido
```

3. Los scripts Python cargarán automáticamente las variables desde `localenv.bat` si existe.

**Nota**: Los archivos `localenv.*` están en `.gitignore` y no se subirán al repositorio.

### Configuración manual

También puedes configurar las variables directamente en tu terminal:

**Linux/macOS:**
```bash
export KONG_ADMIN_URL="http://YOUR_KONG_ADMIN_URL"
export TARGET_HOST="YOUR_TARGET_HOST"
export OLD_HOST="YOUR_OLD_HOST"
export NEW_HOST="YOUR_NEW_HOST"
```

**Windows PowerShell:**
```powershell
$env:KONG_ADMIN_URL = "http://YOUR_KONG_ADMIN_URL"
$env:TARGET_HOST = "YOUR_TARGET_HOST"
$env:OLD_HOST = "YOUR_OLD_HOST"
$env:NEW_HOST = "YOUR_NEW_HOST"
```

**Windows CMD:**
```cmd
set KONG_ADMIN_URL=http://YOUR_KONG_ADMIN_URL
set TARGET_HOST=YOUR_TARGET_HOST
set OLD_HOST=YOUR_OLD_HOST
set NEW_HOST=YOUR_NEW_HOST
```

## Uso

### Paso 1: Configurar variables de entorno

**Linux/macOS:**
```bash
cp localenv.sh.example localenv.sh
nano localenv.sh  # Edita con tus valores
```

**Windows PowerShell:**
```powershell
Copy-Item localenv.ps1.example localenv.ps1
notepad localenv.ps1  # Edita con tus valores
```

**Windows CMD:**
```cmd
copy localenv.bat.example localenv.bat
notepad localenv.bat  REM Edita con tus valores
```

Los scripts Python detectarán automáticamente el sistema operativo y cargarán las variables desde el archivo `localenv.*` correspondiente.

**Alternativa**: También puedes configurar las variables manualmente en tu terminal antes de ejecutar los scripts.

### Paso 2: Instalar dependencias

Instala las dependencias de Python:

```bash
pip install -r requirements.txt
```

### Paso 3: Extraer configuración completa

Ejecuta el script para extraer toda la configuración de servicios con el host de origen:

```bash
python3 extract_configuration.py
```

**Opciones disponibles:**

- `--limit N` o `-l N`: Limita la cantidad de servicios a procesar y guardar (muestreo)
- `--paths PATH` o `-p PATH`: Filtra servicios por path(s). Puede ser un path o varios separados por coma
- `--output FILE` o `-o FILE`: Especifica el archivo de salida

**Características especiales:**

- Si el límite es menor a 5, el script mostrará el JSON completo por consola además de guardarlo
- El script muestra un resumen detallado de la extracción al finalizar

**Ejemplos:**

```bash
# Extraer toda la configuración de todos los servicios
python3 extract_configuration.py

# Extraer solo los primeros 10 servicios encontrados (muestreo)
python3 extract_configuration.py --limit 10

# Filtrar por un path específico
python3 extract_configuration.py --paths /api/v1

# Filtrar por múltiples paths
python3 extract_configuration.py --paths /api/v1,/api/v2

# Combinar límite y filtro de paths
python3 extract_configuration.py --paths /api/v1 --limit 5

# Si el límite es < 5, mostrará JSON completo por consola
python3 extract_configuration.py --limit 3
```

El script:
- Busca todos los servicios con el host configurado en `TARGET_HOST`
- Si se especifica `--paths`, filtra servicios que tengan esos paths en el servicio o en sus rutas
- Extrae la configuración completa de cada servicio
- Extrae todas las rutas asociadas a cada servicio
- Extrae todos los plugins de servicios y rutas
- Crea un archivo `kong_configuration.json` con toda la configuración estructurada
- Muestra un resumen detallado con servicios, rutas y plugins encontrados
- Si el límite es < 5, muestra el JSON completo por consola

### Paso 4: Revisar la configuración (recomendado)

Revisa el archivo generado antes de aplicar cambios:

```bash
# Ver estructura general
cat kong_configuration.json | jq '.[] | {name: .name, routes: (.routes | length), plugins_service: (.plugins | length)}'

# Ver detalles de un servicio específico
cat kong_configuration.json | jq '.[0]'

# Ver solo los nombres de servicios
cat kong_configuration.json | jq -r '.[].name'
```

### Paso 5: Replicar la configuración

Cuando estés listo, ejecuta el script para replicar toda la configuración en el nuevo host:

```bash
python3 apply_configuration.py
```

O si quieres especificar otro archivo de configuración:

```bash
python3 apply_configuration.py --config mi_configuracion.json
```

Si no especificas el archivo, usará `kong_configuration.json` por defecto.

El script:
- Crea cada servicio con su configuración completa (reemplazando el host)
- Crea todas las rutas asociadas a cada servicio
- Crea todos los plugins de servicios y rutas
- Reemplaza automáticamente el host antiguo por el nuevo en todas las configuraciones
- Muestra el progreso detallado y un resumen final con éxitos y fallos por categoría (servicios, rutas, plugins)

## Hosts configurados

- **Host origen**: `YOUR_OLD_HOST` (configurar en `localenv.sh` o variables de entorno)
- **Host destino**: `YOUR_NEW_HOST` (configurar en `localenv.sh` o variables de entorno)

## Requisitos

- Python 3.7 o superior
- `requests` (instalar con `pip install -r requirements.txt`)

## Instalación

1. Clona o descarga este repositorio
2. Instala las dependencias:

```bash
pip install -r requirements.txt
```

O instala directamente:

```bash
pip install requests
```

## Estructura del archivo de configuración

El archivo `kong_configuration.json` tiene una estructura completa que incluye servicios, rutas y plugins:

```json
[
  {
    "name": "mi-servicio",
    "url": "http://YOUR_OLD_HOST:8080/api",
    "protocol": "http",
    "host": "YOUR_OLD_HOST",
    "port": 8080,
    "path": "/api",
    "connect_timeout": 60000,
    "write_timeout": 60000,
    "read_timeout": 60000,
    "plugins": [
      {
        "name": "cors",
        "config": {
          "origins": ["*"],
          "methods": ["GET", "POST"]
        }
      }
    ],
    "routes": [
      {
        "name": "ruta-api",
        "paths": ["/api/v1"],
        "methods": ["GET", "POST"],
        "plugins": [
          {
            "name": "rate-limiting",
            "config": {
              "minute": 100
            }
          }
        ]
      }
    ]
  }
]
```

## Notas importantes

- **Seguridad**: Los archivos `localenv.*` contienen información sensible y están en `.gitignore`. Nunca los subas a un repositorio público. Solo los archivos `.example` deben estar en el repositorio.

- **Compatibilidad**: Los scripts funcionan en Windows (PowerShell y CMD) y Linux/macOS. Detectan automáticamente el sistema operativo y cargan las variables desde el archivo `localenv.*` correspondiente.

- **Reemplazo de host**: El script `apply_configuration.py` reemplaza automáticamente el `OLD_HOST` por `NEW_HOST` en:
  - URLs de servicios
  - Campos `host` de servicios
  - Configuraciones de plugins que contengan el host
  - Cualquier otro campo que contenga el host antiguo

- **Servicios existentes**: Si un servicio ya existe (mismo nombre), el script intentará actualizarlo en lugar de crear uno nuevo.

- **Rutas duplicadas**: Si una ruta ya existe, el script la saltará y continuará con el siguiente elemento.

- **Orden de creación**: Los elementos se crean en este orden:
  1. Servicios
  2. Plugins de servicios
  3. Rutas
  4. Plugins de rutas
