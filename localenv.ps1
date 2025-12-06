# Archivo de configuración local para variables de entorno en Windows (PowerShell)
# IMPORTANTE: Este archivo contiene información sensible. NO lo subas a un repositorio público.
# Copia este archivo desde localenv.ps1.example y ajusta los valores según tu entorno:
#   Copy-Item localenv.ps1.example localenv.ps1
#   notepad localenv.ps1  # o usa tu editor preferido
# Uso: . .\localenv.ps1

# URL del Admin API de Kong
$env:KONG_ADMIN_URL = "http://YOUR_KONG_ADMIN_URL"

# Host origen que se buscará en los servicios
$env:TARGET_HOST = "YOUR_TARGET_HOST"

# Host destino al que se migrarán los servicios
$env:OLD_HOST = "YOUR_OLD_HOST"
$env:NEW_HOST = "YOUR_NEW_HOST"

# Archivo de salida para la configuración completa
$env:OUTPUT_FILE = "kong_configuration.json"

