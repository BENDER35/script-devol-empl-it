# Instrucciones de Uso: Scraper de Empleos (Multimotor - Bing / Google)

Este script permite elegir entre Bing y Google para realizar una búsqueda exhaustiva de empleos de informática en Madrid.

## 1. Configuración del Entorno Virtual (Virtualenv)

Es recomendable usar un entorno virtual para mantener las dependencias aisladas.

### En Linux / macOS:
```bash
# Crear el entorno virtual
python3 -m venv venv

# Activar el entorno
source venv/bin/activate
```

### En Windows:
```bash
# Crear el entorno virtual
python -m venv venv

# Activar el entorno
.\venv\Scripts\activate
```

## 2. Instalación de Dependencias

Una vez activado el entorno, instala las librerías necesarias:

```bash
pip install requests beautifulsoup4 duckduckgo-search
```

## 3. Ejecución del Script

Para ejecutar el buscador multimotor:

1. Asegúrate de tener el archivo `buscar_empleos_v2.py` en tu carpeta.
2. Ejecuta el comando:
   ```bash
   python buscar_empleos_v2.py
   ```
3. El script preguntará: `¿Deseas buscar en Google (G) o Bing (B)?`. Escribe **B** para Bing o **G** para Google y pulsa Enter.

## 4. Resultados y Secciones

El script generará un archivo (ej. `empleos_madrid_bing.txt`) con dos secciones:

1. **RESULTADOS DETALLADOS:** Análisis profundo de los 10 primeros resultados encontrados, incluyendo contacto y redes sociales.
2. **BUSQUEDA GENERAL:** Listado de hasta 500 resultados adicionales (títulos, resúmenes y enlaces) para una cobertura máxima.
