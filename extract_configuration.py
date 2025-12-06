#!/usr/bin/env python3
"""
Script para extraer la configuración completa de servicios de Kong (servicios, rutas, plugins)
que tienen configurado un host específico.
"""

import argparse
import json
import os
import sys
from typing import List, Dict, Any, Optional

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


def get_plugins(kong_url: str, entity_type: str, entity_id: str) -> List[Dict[str, Any]]:
    """Obtiene plugins de un servicio o ruta"""
    url = f"{kong_url}/{entity_type}/{entity_id}/plugins"
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        plugins = []
        for plugin in data.get("data", []):
            # Limpiar campos temporales
            plugin_clean = {k: v for k, v in plugin.items() 
                          if k not in ["id", "created_at", "updated_at", "service", "route", "consumer", "consumer_group"]}
            plugins.append(plugin_clean)
        
        return plugins
    except Exception as e:
        print(f"    ⚠️  Error al obtener plugins: {e}")
        return []


def extract_configuration(
    kong_url: str,
    target_host: str,
    max_services: Optional[int] = None,
    filter_paths: Optional[List[str]] = None,
    output_file: str = "kong_configuration.json"
) -> Dict[str, Any]:
    """Extrae la configuración completa de servicios de Kong"""
    
    print(f"🔍 Extrayendo configuración completa de servicios con host: {target_host}")
    print(f"📡 Conectando a: {kong_url}")
    if max_services:
        print(f"📊 Modo muestreo: Se procesarán máximo {max_services} servicios")
    if filter_paths:
        print(f"🔍 Filtrando por path(s): {', '.join(filter_paths)}")
    print()
    
    # Obtener lista de servicios
    print("Obteniendo lista de servicios...")
    try:
        response = requests.get(f"{kong_url}/services", timeout=30)
        response.raise_for_status()
        services_data = response.json()
        service_ids = [s["id"] for s in services_data.get("data", [])]
    except Exception as e:
        print(f"❌ Error al obtener servicios: {e}")
        sys.exit(1)
    
    if not service_ids:
        print("❌ No se pudieron obtener los servicios. Verifica la URL de Kong Admin.")
        sys.exit(1)
    
    configurations = []
    total = 0
    matched = 0
    total_routes = 0
    total_plugins = 0
    
    for service_id in service_ids:
        total += 1
        print(f"Verificando servicio: {service_id}")
        
        try:
            # Obtener información completa del servicio
            response = requests.get(f"{kong_url}/services/{service_id}", timeout=30)
            response.raise_for_status()
            service_data = response.json()
        except Exception as e:
            print(f"  ⚠️  Error al obtener servicio: {e}")
            continue
        
        # Verificar si el servicio tiene el host en la URL
        service_url = service_data.get("url", "")
        service_host = service_data.get("host", "")
        
        # Verificar si el host objetivo está en la URL o en el campo host
        if target_host not in service_url and service_host != target_host:
            continue
        
        # Si hay filtro de paths, verificar que el servicio o sus rutas coincidan
        if filter_paths:
            match_by_path = False
            service_path = service_data.get("path", "")
            
            # Verificar path del servicio
            for filter_path in filter_paths:
                if filter_path in service_path or service_path == filter_path:
                    match_by_path = True
                    break
            
            # Si no coincide el path del servicio, verificar rutas
            if not match_by_path:
                try:
                    routes_response = requests.get(f"{kong_url}/services/{service_id}/routes", timeout=30)
                    routes_response.raise_for_status()
                    routes_data = routes_response.json()
                    
                    for route in routes_data.get("data", []):
                        route_paths = route.get("paths", [])
                        for route_path in route_paths:
                            for filter_path in filter_paths:
                                if filter_path in route_path or route_path == filter_path:
                                    match_by_path = True
                                    break
                            if match_by_path:
                                break
                        if match_by_path:
                            break
                except Exception:
                    pass
            
            # Si no coincide con ningún path, saltar este servicio
            if not match_by_path:
                continue
        
        matched += 1
        print(f"  ✅ Encontrado! Host: {service_host}, URL: {service_url}")
        
        # Limpiar campos temporales del servicio
        service_clean = {k: v for k, v in service_data.items() 
                        if k not in ["id", "created_at", "updated_at"]}
        
        # Obtener rutas del servicio
        print("    📍 Obteniendo rutas del servicio...")
        routes_list = []
        try:
            routes_response = requests.get(f"{kong_url}/services/{service_id}/routes", timeout=30)
            routes_response.raise_for_status()
            routes_data = routes_response.json()
            
            for route in routes_data.get("data", []):
                route_id = route.get("id")
                route_clean = {k: v for k, v in route.items() 
                             if k not in ["id", "created_at", "updated_at", "service"]}
                
                # Obtener plugins de la ruta
                print(f"      🔌 Obteniendo plugins de la ruta {route_id}...")
                route_plugins = get_plugins(kong_url, "routes", route_id)
                total_plugins += len(route_plugins)
                route_clean["plugins"] = route_plugins
                
                routes_list.append(route_clean)
            
            total_routes += len(routes_list)
            if routes_list:
                print(f"    📍 Encontradas {len(routes_list)} ruta(s)")
        except Exception as e:
            print(f"    ⚠️  Error al obtener rutas: {e}")
        
        service_clean["routes"] = routes_list
        
        # Obtener plugins del servicio
        print("    🔌 Obteniendo plugins del servicio...")
        service_plugins = get_plugins(kong_url, "services", service_id)
        total_plugins += len(service_plugins)
        service_clean["plugins"] = service_plugins
        
        configurations.append(service_clean)
        
        # Si se especificó un límite y ya alcanzamos ese límite, detener el procesamiento
        if max_services and len(configurations) >= max_services:
            print()
            print(f"⚠️  Límite de muestreo alcanzado ({max_services} servicios). Deteniendo búsqueda...")
            break
    
    print()
    print("----------------------------------")
    print("📊 Resumen:")
    print(f"   Total de servicios revisados: {total}")
    print(f"   Servicios encontrados: {matched}")
    print(f"   Rutas encontradas: {total_routes}")
    print(f"   Plugins encontrados: {total_plugins}")
    if max_services:
        print(f"   Servicios guardados (muestreo): {len(configurations)}")
        if matched > len(configurations):
            print(f"   ⚠️  Nota: Se encontraron {matched} servicios pero solo se guardaron {len(configurations)} por el límite de muestreo")
    else:
        print(f"   Servicios guardados: {len(configurations)}")
    print("----------------------------------")
    
    # Guardar en archivo
    if configurations:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(configurations, f, indent=2, ensure_ascii=False)
        
        print()
        print(f"✅ Configuración guardada en: {output_file}")
        print()
        print("📄 Vista previa del archivo:")
        for config in configurations[:10]:
            service_name = config.get("name", "sin nombre")
            routes_count = len(config.get("routes", []))
            plugins_service = len(config.get("plugins", []))
            plugins_routes = sum(len(r.get("plugins", [])) for r in config.get("routes", []))
            print(f"  Servicio: {service_name} - Rutas: {routes_count} - Plugins servicio: {plugins_service} - Plugins rutas: {plugins_routes}")
        
        # Si el límite es menor a 5, mostrar JSON completo por consola
        if max_services and max_services < 5:
            print()
            print("=" * 50)
            print("📄 JSON COMPLETO:")
            print("=" * 50)
            print(json.dumps(configurations, indent=2, ensure_ascii=False))
            print("=" * 50)
    else:
        print()
        print("⚠️  No se encontraron servicios con el host especificado.")
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2)
    
    return {
        "total": total,
        "matched": matched,
        "saved": len(configurations),
        "routes": total_routes,
        "plugins": total_plugins
    }


def main():
    parser = argparse.ArgumentParser(
        description="Extrae la configuración completa de servicios de Kong",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  %(prog)s
  %(prog)s --limit 10
  %(prog)s --paths /api/v1
  %(prog)s --paths /api/v1,/api/v2 --limit 5
        """
    )
    
    parser.add_argument(
        "--limit", "-l",
        type=int,
        metavar="N",
        help="Limita la cantidad de servicios a procesar y guardar (muestreo)"
    )
    
    parser.add_argument(
        "--paths", "-p",
        type=str,
        metavar="PATH",
        help="Filtra servicios por path(s). Puede ser un path o varios separados por coma"
    )
    
    parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        metavar="FILE",
        help="Archivo de salida (por defecto: kong_configuration.json o OUTPUT_FILE de localenv.sh)"
    )
    
    args = parser.parse_args()
    
    # Cargar variables de entorno
    load_localenv()
    
    # Obtener variables de entorno
    kong_url = os.environ.get("KONG_ADMIN_URL")
    target_host = os.environ.get("TARGET_HOST")
    output_file = args.output or os.environ.get("OUTPUT_FILE", "kong_configuration.json")
    
    if not kong_url:
        print("❌ Error: KONG_ADMIN_URL no está configurada")
        print("   Configura la variable de entorno o crea un archivo localenv.sh")
        sys.exit(1)
    
    if not target_host:
        print("❌ Error: TARGET_HOST no está configurada")
        print("   Configura la variable de entorno o crea un archivo localenv.sh")
        sys.exit(1)
    
    # Procesar paths si se especificaron
    filter_paths = None
    if args.paths:
        filter_paths = [p.strip() for p in args.paths.split(",")]
    
    # Extraer configuración
    result = extract_configuration(
        kong_url=kong_url,
        target_host=target_host,
        max_services=args.limit,
        filter_paths=filter_paths,
        output_file=output_file
    )
    
    # Mostrar resumen final
    print()
    print("=" * 50)
    print("📊 RESUMEN FINAL DE EXTRACCIÓN")
    print("=" * 50)
    print(f"✅ Servicios procesados: {result['saved']}")
    print(f"📍 Rutas extraídas: {result['routes']}")
    print(f"🔌 Plugins extraídos: {result['plugins']}")
    print(f"📄 Archivo generado: {output_file}")
    print("=" * 50)


if __name__ == "__main__":
    main()

