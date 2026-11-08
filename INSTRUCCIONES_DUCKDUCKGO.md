# Instrucciones de Uso: Scraper de Empleos (DuckDuckGo / Google)

Este script permite realizar una búsqueda profunda y una búsqueda general de ofertas de empleo de informática en Madrid.

## 1. Configuración del Entorno Virtual (Virtualenv)

Es recomendable usar un entorno virtual para no interferir con otras instalaciones de Python en tu sistema.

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

Para ejecutar el buscador de DuckDuckGo/Google:

1. Asegúrate de tener el archivo `buscar_empleos.py` en tu carpeta.
2. Ejecuta el comando:
   ```bash
   python buscar_empleos.py
   ```

## 4. Resultados y Secciones

El script generará un archivo llamado `empleos_madrid.txt` con dos secciones diferenciadas:

1. **RESULTADOS DETALLADOS:** Contiene el análisis profundo de los primeros 10 resultados (Título, Descripción, Teléfono, Correo, Redes Sociales y Enlace).
2. **BUSQUEDA GENERAL:** Una lista de hasta 500 resultados (títulos y enlaces) obtenidos directamente del buscador para dar una visión global del mercado.
