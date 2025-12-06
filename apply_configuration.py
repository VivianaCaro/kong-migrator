#!/usr/bin/env python3
"""
Script para replicar la configuración completa de Kong en otro host.
"""

import argparse
import json
import os
import sys
from typing import Dict, Any, List, Optional

try:
    import requests
except ImportError:
    print("❌ Error: Se requiere el módulo 'requests'")
    print("   Instálalo con: pip install requests")
    sys.exit(1)


def load_localenv():
    """Carga variables de entorno desde archivos localenv según el sistema operativo"""
    import platform
    
    # Detectar sistema operativo
    system = platform.system().lower()
    
    # Intentar cargar según el sistema
    if system == "windows":
        # Windows: intentar PowerShell primero, luego CMD
        for env_file in ["localenv.ps1", "localenv.bat"]:
            if os.path.exists(env_file):
                try:
                    with open(env_file, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            # PowerShell: $env:VAR = "value"
                            if line.startswith("$env:") and "=" in line:
                                parts = line.replace("$env:", "").split("=", 1)
                                if len(parts) == 2:
                                    key = parts[0].strip()
                                    value = parts[1].strip().strip('"\'')
                                    os.environ[key] = value
                            # CMD: set VAR=value
                            elif line.startswith("set ") and "=" in line and not line.startswith("REM"):
                                parts = line.replace("set ", "").split("=", 1)
                                if len(parts) == 2:
                                    key = parts[0].strip()
                                    value = parts[1].strip()
                                    os.environ[key] = value
                except Exception:
                    continue
                break
    else:
        # Linux/macOS: usar localenv.sh
        if os.path.exists("localenv.sh"):
            try:
                with open("localenv.sh", "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("export ") and "=" in line:
                            key, value = line.replace("export ", "").split("=", 1)
                            value = value.strip('"\'')
                            os.environ[key] = value
            except Exception:
                pass


def replace_host_in_data(data: Any, old_host: str, new_host: str) -> Any:
    """Reemplaza el host antiguo por el nuevo en cualquier estructura de datos"""
    if isinstance(data, dict):
        result = {}
        for key, value in data.items():
            if key in ["url", "host"] and isinstance(value, str):
                result[key] = value.replace(old_host, new_host)
            elif key == "config" and isinstance(value, dict):
                result[key] = replace_host_in_data(value, old_host, new_host)
            else:
                result[key] = replace_host_in_data(value, old_host, new_host)
        return result
    elif isinstance(data, list):
        return [replace_host_in_data(item, old_host, new_host) for item in data]
    elif isinstance(data, str):
        return data.replace(old_host, new_host)
    else:
        return data


def apply_configuration(
    kong_url: str,
    old_host: str,
    new_host: str,
    config_file: str
) -> Dict[str, int]:
    """Replica la configuración completa en Kong"""
    
    print("🔄 Replicando configuración completa de Kong")
    print(f"📡 Conectando a: {kong_url}")
    print(f"📄 Archivo de configuración: {config_file}")
    print(f"🔄 Reemplazando host: {old_host}")
    print(f"   Por: {new_host}")
    print()
    
    # Leer configuración
    try:
        with open(config_file, "r", encoding="utf-8") as f:
            configurations = json.load(f)
    except FileNotFoundError:
        print(f"❌ Error: No se encontró el archivo {config_file}")
        print("   Ejecuta primero extract_configuration.py para generar el archivo de configuración")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"❌ Error al leer el archivo JSON: {e}")
        sys.exit(1)
    
    if not configurations:
        print("⚠️  El archivo de configuración está vacío. No hay servicios para replicar.")
        return {"services": 0, "routes": 0, "plugins": 0}
    
    print(f"📊 Servicios a replicar: {len(configurations)}")
    print()
    
    stats = {
        "success_services": 0,
        "failed_services": 0,
        "success_routes": 0,
        "failed_routes": 0,
        "success_plugins": 0,
        "failed_plugins": 0
    }
    
    for service in configurations:
        service_name = service.get("name", "sin-nombre")
        
        print("=" * 50)
        print(f"📦 Procesando servicio: {service_name}")
        print("=" * 50)
        
        # Preparar datos del servicio reemplazando el host
        service_data = {k: v for k, v in service.items() if k not in ["routes", "plugins"]}
        service_data = replace_host_in_data(service_data, old_host, new_host)
        
        # Crear el servicio
        print("  🔄 Creando servicio...")
        try:
            response = requests.post(
                f"{kong_url}/services",
                json=service_data,
                headers={"Content-Type": "application/json"},
                timeout=30
            )
            
            if response.status_code == 409 or "already exists" in response.text.lower():
                # Servicio ya existe, intentar actualizar
                print("  ⚠️  El servicio ya existe, actualizando...")
                try:
                    # Intentar obtener por nombre
                    get_response = requests.get(f"{kong_url}/services/{service_name}", timeout=30)
                    if get_response.status_code == 200:
                        service_id = get_response.json().get("id")
                        if service_id:
                            response = requests.patch(
                                f"{kong_url}/services/{service_id}",
                                json=service_data,
                                headers={"Content-Type": "application/json"},
                                timeout=30
                            )
                            if response.status_code in [200, 201]:
                                print("  ✅ Servicio actualizado correctamente")
                                stats["success_services"] += 1
                            else:
                                print(f"  ❌ Error al actualizar servicio: {response.text}")
                                stats["failed_services"] += 1
                                continue
                        else:
                            print("  ❌ No se pudo obtener el ID del servicio existente")
                            stats["failed_services"] += 1
                            continue
                    else:
                        print(f"  ❌ Error al obtener servicio existente: {get_response.text}")
                        stats["failed_services"] += 1
                        continue
                except Exception as e:
                    print(f"  ❌ Error al actualizar servicio: {e}")
                    stats["failed_services"] += 1
                    continue
            elif response.status_code in [200, 201]:
                print("  ✅ Servicio creado correctamente")
                stats["success_services"] += 1
            else:
                print(f"  ❌ Error al crear servicio: {response.text}")
                stats["failed_services"] += 1
                continue
            
            # Obtener ID del servicio
            if response.status_code in [200, 201]:
                service_id = response.json().get("id")
                if not service_id:
                    # Intentar obtener por nombre
                    get_response = requests.get(f"{kong_url}/services/{service_name}", timeout=30)
                    if get_response.status_code == 200:
                        service_id = get_response.json().get("id")
            
            if not service_id:
                print("  ❌ No se pudo obtener el ID del servicio. Saltando rutas y plugins.")
                continue
            
            # Crear plugins del servicio
            service_plugins = service.get("plugins", [])
            if service_plugins:
                print(f"  🔌 Creando {len(service_plugins)} plugin(s) del servicio...")
                for plugin in service_plugins:
                    plugin_name = plugin.get("name", "unknown")
                    plugin_data = {k: v for k, v in plugin.items() 
                                 if k not in ["id", "created_at", "updated_at", "service", "route", "consumer", "consumer_group"]}
                    plugin_data = replace_host_in_data(plugin_data, old_host, new_host)
                    
                    try:
                        plugin_response = requests.post(
                            f"{kong_url}/services/{service_id}/plugins",
                            json=plugin_data,
                            headers={"Content-Type": "application/json"},
                            timeout=30
                        )
                        if plugin_response.status_code in [200, 201]:
                            print(f"    ✅ Plugin '{plugin_name}' creado")
                            stats["success_plugins"] += 1
                        else:
                            print(f"    ❌ Error al crear plugin '{plugin_name}': {plugin_response.text}")
                            stats["failed_plugins"] += 1
                    except Exception as e:
                        print(f"    ❌ Error al crear plugin '{plugin_name}': {e}")
                        stats["failed_plugins"] += 1
            
            # Crear rutas del servicio
            routes = service.get("routes", [])
            if routes:
                print(f"  📍 Creando {len(routes)} ruta(s)...")
                for route in routes:
                    route_name = route.get("name", "sin-nombre")
                    route_data = {k: v for k, v in route.items() 
                                if k not in ["id", "created_at", "updated_at", "service", "plugins"]}
                    
                    try:
                        route_response = requests.post(
                            f"{kong_url}/services/{service_id}/routes",
                            json=route_data,
                            headers={"Content-Type": "application/json"},
                            timeout=30
                        )
                        
                        if route_response.status_code == 409 or "already exists" in route_response.text.lower():
                            print(f"    ⚠️  La ruta '{route_name}' ya existe, saltando...")
                            stats["failed_routes"] += 1
                            continue
                        elif route_response.status_code in [200, 201]:
                            print(f"    ✅ Ruta '{route_name}' creada")
                            stats["success_routes"] += 1
                            route_id = route_response.json().get("id")
                            
                            # Crear plugins de la ruta
                            route_plugins = route.get("plugins", [])
                            if route_plugins and route_id:
                                print(f"      🔌 Creando {len(route_plugins)} plugin(s) de la ruta...")
                                for plugin in route_plugins:
                                    plugin_name = plugin.get("name", "unknown")
                                    plugin_data = {k: v for k, v in plugin.items() 
                                                 if k not in ["id", "created_at", "updated_at", "service", "route", "consumer", "consumer_group"]}
                                    plugin_data = replace_host_in_data(plugin_data, old_host, new_host)
                                    
                                    try:
                                        plugin_response = requests.post(
                                            f"{kong_url}/routes/{route_id}/plugins",
                                            json=plugin_data,
                                            headers={"Content-Type": "application/json"},
                                            timeout=30
                                        )
                                        if plugin_response.status_code in [200, 201]:
                                            print(f"        ✅ Plugin '{plugin_name}' creado")
                                            stats["success_plugins"] += 1
                                        else:
                                            print(f"        ❌ Error al crear plugin '{plugin_name}': {plugin_response.text}")
                                            stats["failed_plugins"] += 1
                                    except Exception as e:
                                        print(f"        ❌ Error al crear plugin '{plugin_name}': {e}")
                                        stats["failed_plugins"] += 1
                        else:
                            print(f"    ❌ Error al crear ruta '{route_name}': {route_response.text}")
                            stats["failed_routes"] += 1
                    except Exception as e:
                        print(f"    ❌ Error al crear ruta '{route_name}': {e}")
                        stats["failed_routes"] += 1
        except Exception as e:
            print(f"  ❌ Error general al procesar servicio: {e}")
            stats["failed_services"] += 1
            continue
        
        print()
    
    print("=" * 50)
    print("📊 Resumen de replicación:")
    print("=" * 50)
    print("   Servicios:")
    print(f"     ✅ Exitosos: {stats['success_services']}")
    print(f"     ❌ Fallidos: {stats['failed_services']}")
    print("   Rutas:")
    print(f"     ✅ Exitosas: {stats['success_routes']}")
    print(f"     ❌ Fallidas: {stats['failed_routes']}")
    print("   Plugins:")
    print(f"     ✅ Exitosos: {stats['success_plugins']}")
    print(f"     ❌ Fallidos: {stats['failed_plugins']}")
    print("=" * 50)
    
    if stats["failed_services"] == 0 and stats["failed_routes"] == 0 and stats["failed_plugins"] == 0:
        print()
        print("🎉 ¡Replicación completada exitosamente!")
        return stats
    else:
        print()
        print("⚠️  Algunos elementos no pudieron ser replicados. Revisa los errores arriba.")
        return stats


def main():
    parser = argparse.ArgumentParser(
        description="Replica la configuración completa de Kong en otro host"
    )
    
    parser.add_argument(
        "--config", "-c",
        type=str,
        default=None,
        metavar="FILE",
        help="Archivo de configuración (por defecto: kong_configuration.json o OUTPUT_FILE de localenv.sh)"
    )
    
    args = parser.parse_args()
    
    # Cargar variables de entorno
    load_localenv()
    
    # Obtener variables de entorno
    kong_url = os.environ.get("KONG_ADMIN_URL")
    old_host = os.environ.get("OLD_HOST")
    new_host = os.environ.get("NEW_HOST")
    config_file = args.config or os.environ.get("OUTPUT_FILE", "kong_configuration.json")
    
    if not kong_url:
        print("❌ Error: KONG_ADMIN_URL no está configurada")
        print("   Configura la variable de entorno o crea un archivo localenv.sh")
        sys.exit(1)
    
    if not old_host:
        print("❌ Error: OLD_HOST no está configurada")
        print("   Configura la variable de entorno o crea un archivo localenv.sh")
        sys.exit(1)
    
    if not new_host:
        print("❌ Error: NEW_HOST no está configurada")
        print("   Configura la variable de entorno o crea un archivo localenv.sh")
        sys.exit(1)
    
    # Aplicar configuración
    apply_configuration(
        kong_url=kong_url,
        old_host=old_host,
        new_host=new_host,
        config_file=config_file
    )


if __name__ == "__main__":
    main()

