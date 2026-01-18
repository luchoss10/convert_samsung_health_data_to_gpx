#!/usr/bin/env python3
"""
Conversor de datos de Samsung Health a formato GPX para Garmin Connect.
Soporta la estructura de exportación actual de Samsung Health.
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path

ISO_DATE_TIME_FORMAT = '%Y-%m-%dT%H:%M:%SZ'


def unix_ms_to_datetime(unix_ms):
    """Convierte timestamp Unix en milisegundos a datetime."""
    return datetime.utcfromtimestamp(unix_ms / 1000)


def unix_ms_to_iso(unix_ms):
    """Convierte timestamp Unix en milisegundos a formato ISO."""
    dt = unix_ms_to_datetime(unix_ms)
    return dt.strftime(ISO_DATE_TIME_FORMAT)


def get_exercise_type_name(exercise_type):
    """Convierte el código de tipo de ejercicio a nombre legible."""
    exercise_types = {
        1001: "Caminar",
        1002: "Correr", 
        11007: "Correr",
        13001: "Caminar",
        14001: "Ciclismo",
        15001: "Ciclismo",
        9002: "Gimnasio",
        10001: "Natación",
        0: "Otro",
    }
    return exercise_types.get(exercise_type, f"Ejercicio_{exercise_type}")


def find_json_files(base_path):
    """
    Busca todos los archivos JSON de ejercicios con datos de ubicación.
    Retorna un diccionario con UUID como clave y lista de archivos como valor.
    """
    exercises = {}
    exercise_path = Path(base_path) / "jsons" / "com.samsung.shealth.exercise"
    
    if not exercise_path.exists():
        print(f"❌ No se encontró la carpeta de ejercicios en: {exercise_path}")
        return exercises
    
    # Buscar en todas las subcarpetas (0-9, a-f)
    for subdir in exercise_path.iterdir():
        if subdir.is_dir():
            for file in subdir.iterdir():
                if file.suffix == '.json':
                    # Extraer UUID del nombre del archivo
                    # Formato: UUID.tipo_de_dato.json
                    parts = file.stem.split('.')
                    if len(parts) >= 2:
                        uuid = parts[0]
                        file_type = '.'.join(parts[1:])
                        
                        if uuid not in exercises:
                            exercises[uuid] = {}
                        exercises[uuid][file_type] = file
    
    return exercises


def merge_data(live_data, location_data):
    """
    Combina datos de live_data y location_data basándose en start_time.
    """
    merged = {}
    
    # Procesar location_data primero (tiene lat/lon)
    for point in location_data:
        if 'start_time' in point:
            st = point['start_time']
            if st not in merged:
                merged[st] = {}
            merged[st].update(point)
    
    # Agregar datos de live_data (heart_rate, cadence, etc.)
    for point in live_data:
        if 'start_time' in point:
            st = point['start_time']
            # Solo agregar a puntos que ya tienen ubicación
            # o crear nuevos si tienen datos útiles
            if st not in merged:
                merged[st] = {}
            # No sobrescribir lat/lon si ya existen
            for key, value in point.items():
                if key not in merged[st] or key not in ['latitude', 'longitude']:
                    merged[st][key] = value
    
    # Ordenar por tiempo y filtrar solo puntos con ubicación
    sorted_times = sorted(merged.keys())
    result = []
    for t in sorted_times:
        if merged[t].get('latitude') and merged[t].get('longitude'):
            result.append(merged[t])
    
    return result


def create_gpx(data, exercise_name, start_time_str):
    """
    Crea contenido GPX a partir de los datos de ejercicio.
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<gpx creator="SamsungHealthConverter" version="1.1" '
        'xmlns="http://www.topografix.com/GPX/1/1" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:gpxtpx="http://www.garmin.com/xmlschemas/TrackPointExtension/v1" '
        'xsi:schemaLocation="http://www.topografix.com/GPX/1/1 http://www.topografix.com/GPX/1/1/gpx.xsd">',
        '<metadata>',
        f'<time>{start_time_str}</time>',
        '</metadata>',
        '<trk>',
        f'<name>{exercise_name}</name>',
        '<trkseg>'
    ]
    
    points_written = 0
    for point in data:
        lat = point.get('latitude')
        lon = point.get('longitude')
        
        if lat is None or lon is None:
            continue
            
        time_str = unix_ms_to_iso(point['start_time'])
        
        lines.append(f'<trkpt lat="{lat}" lon="{lon}">')
        lines.append(f'<time>{time_str}</time>')
        
        # Elevación
        if point.get('altitude'):
            lines.append(f'<ele>{point["altitude"]}</ele>')
        
        # Extensiones (frecuencia cardíaca, cadencia)
        extensions = []
        if point.get('heart_rate'):
            extensions.append(f'<gpxtpx:hr>{int(point["heart_rate"])}</gpxtpx:hr>')
        if point.get('cadence'):
            extensions.append(f'<gpxtpx:cad>{int(point["cadence"])}</gpxtpx:cad>')
        
        if extensions:
            lines.append('<extensions>')
            lines.append('<gpxtpx:TrackPointExtension>')
            lines.extend(extensions)
            lines.append('</gpxtpx:TrackPointExtension>')
            lines.append('</extensions>')
        
        lines.append('</trkpt>')
        points_written += 1
    
    lines.extend([
        '</trkseg>',
        '</trk>',
        '</gpx>'
    ])
    
    return '\n'.join(lines), points_written


def main():
    if len(sys.argv) < 2:
        print("Uso: python3 convert_samsung_to_gpx.py /ruta/a/carpeta/samsung_health")
        print("\nEjemplo:")
        print("  python3 convert_samsung_to_gpx.py ./samsunghealth_jolvylml_20260117191180")
        sys.exit(1)
    
    base_path = sys.argv[1]
    
    if not os.path.exists(base_path):
        print(f"❌ La carpeta no existe: {base_path}")
        sys.exit(2)
    
    # Crear carpeta de salida
    output_dir = Path("output_gpx")
    output_dir.mkdir(exist_ok=True)
    
    print(f"📂 Buscando ejercicios en: {base_path}")
    exercises = find_json_files(base_path)
    
    if not exercises:
        print("❌ No se encontraron archivos de ejercicio.")
        sys.exit(3)
    
    print(f"📋 Se encontraron {len(exercises)} ejercicios")
    
    converted = 0
    skipped_no_location = 0
    skipped_small = 0
    errors = 0
    
    for uuid, files in exercises.items():
        # Buscar archivo de ubicación
        location_file = None
        live_file = None
        
        for file_type, file_path in files.items():
            if 'location_data' in file_type and 'internal' not in file_type:
                location_file = file_path
            elif 'live_data' in file_type and 'internal' not in file_type:
                live_file = file_path
        
        if not location_file:
            skipped_no_location += 1
            continue
        
        try:
            # Cargar datos de ubicación
            with open(location_file, 'r') as f:
                location_data = json.load(f)
            
            if not location_data or len(location_data) < 5:
                skipped_small += 1
                continue
            
            # Cargar datos de live (heart rate, etc.)
            live_data = []
            if live_file and live_file.exists():
                with open(live_file, 'r') as f:
                    live_data = json.load(f)
            
            # Combinar datos
            merged_data = merge_data(live_data, location_data)
            
            if len(merged_data) < 5:
                skipped_small += 1
                continue
            
            # Obtener tiempo de inicio
            start_time = merged_data[0]['start_time']
            start_dt = unix_ms_to_datetime(start_time)
            
            # Crear nombre de archivo
            date_str = start_dt.strftime('%Y-%m-%d_%H%M')
            exercise_name = f"Ejercicio {date_str}"
            
            # Generar GPX
            gpx_content, points = create_gpx(merged_data, exercise_name, unix_ms_to_iso(start_time))
            
            # Guardar archivo
            output_file = output_dir / f"{date_str}_{uuid[:8]}.gpx"
            with open(output_file, 'w') as f:
                f.write(gpx_content)
            
            print(f"✅ Convertido: {output_file.name} ({points} puntos)")
            converted += 1
            
        except Exception as e:
            print(f"❌ Error procesando {uuid}: {e}")
            errors += 1
    
    print("\n" + "="*50)
    print("📊 Resumen:")
    print(f"   ✅ Converted: {converted}")
    print(f"   ⏭️  No GPS: {skipped_no_location}")
    print(f"   📏 Too small: {skipped_small}")
    print(f"   ❌ Errors: {errors}")
    print(f"\n📁 GPX files saved in: {output_dir.absolute()}")
    print("\n💡 You can now upload the GPX files to Garmin Connect:")
    print("   1. Go to https://connect.garmin.com")
    print("   2. Click on 'Import Data' or '+' > 'Import Activity'")
    print("   3. Select the generated GPX files from the output_gpx folder.")


if __name__ == "__main__":
    main()
