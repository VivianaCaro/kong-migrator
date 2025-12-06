#!/bin/bash

# Archivo de configuración local para variables de entorno
# IMPORTANTE: Este archivo contiene información sensible. NO lo subas a un repositorio público.
# Copia este archivo desde localenv.sh.example y ajusta los valores según tu entorno:
# cp localenv.sh.example localenv.sh

# URL del Admin API de Kong
export KONG_ADMIN_URL="http://YOUR_KONG_ADMIN_URL"

# Host origen que se buscará en los servicios
export TARGET_HOST="YOUR_TARGET_HOST"

# Host destino al que se migrarán los servicios
export OLD_HOST="YOUR_OLD_HOST"
export NEW_HOST="YOUR_NEW_HOST"

# Archivo de salida para la configuración completa
export OUTPUT_FILE="kong_configuration.json"

