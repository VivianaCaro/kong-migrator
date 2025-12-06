@echo off
REM Archivo de configuración local para variables de entorno en Windows (CMD)
REM IMPORTANTE: Este archivo contiene información sensible. NO lo subas a un repositorio público.
REM Copia este archivo desde localenv.bat.example y ajusta los valores según tu entorno:
REM   copy localenv.bat.example localenv.bat
REM   notepad localenv.bat  REM o usa tu editor preferido
REM Uso: localenv.bat

REM URL del Admin API de Kong
set KONG_ADMIN_URL=http://YOUR_KONG_ADMIN_URL

REM Host origen que se buscará en los servicios
set TARGET_HOST=YOUR_TARGET_HOST

REM Host destino al que se migrarán los servicios
set OLD_HOST=YOUR_OLD_HOST
set NEW_HOST=YOUR_NEW_HOST

REM Archivo de salida para la configuración completa
set OUTPUT_FILE=kong_configuration.json

