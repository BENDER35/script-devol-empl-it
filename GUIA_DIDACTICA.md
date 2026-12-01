# 📚 Guía Didáctica: Scripts de Búsqueda IT - Madrid

## Introducción

Esta guía te enseñará a usar, comprender y mejorar todos los scripts de esta colección para búsqueda de empleos y empresas del sector tecnológico en Madrid.

### Objetivo
Automatizar la búsqueda de ofertas de empleo y perfiles de empresas utilizando:
- **DuckDuckGo Search** como motor de búsqueda principal
- **API de Gemini AI** (opcional, con modo FREE compatible) para extracción estructurada de datos
- **BeautifulSoup + regex** para extracción básica de datos de las webs visitadas

---

## Parte 1: Arquitectura de los Scripts

### Estructura de Capas (Capa a Capa)

Todos los scripts siguen esta arquitectura, aunque algunos la ocultan por simplicidad:

```
Layer 1: SEARCH (Búsqueda)
  └── DuckDuckGo API (DDGS) → URLs de ofertas/empresas

Layer 2: FETCH (Descarga)
  ├── HTTP Request con User-Agent rotation
  ├── curl_cffi (evasión Cloudflare/WAF) - version PRO
  └── requests clásico - fallback

Layer 3: PARSE (Extracción)
  ├── BeautifulSoup HTML parsing
  ├── Regex patterns para emails, phones, addresses
  └── Opcional: Gemini AI para estructuración avanzada

Layer 4: AI (Gemini) - Solo versiones PRO
  ├── Prompt engineering estructurado
  ├── Schema Pydantic para validación de salida
  └── JSON response parsing

Layer 5: EXPORT (Salida)
  ├── Archivo TXT formateado
  └── Archivo CSV (formato Excel punto y coma)
```

### Flujo de Datos Completo (Versión PRO)

1. **Búsqueda**: `DDGS.text(query)` → lista de resultados (título, body, href)
2. **Filtrado**: Eliminar duplicados por dominio, filtrar portales protegidos (LinkedIn, Indeed, etc.)
3. **Procesamiento por cada URL**:
   a. `fetch_html(url)` → contenido HTML (o "PORTAL_PROTEGIDO")
   b. `clean_html_text(html)` → texto limpio (quitando scripts, estilos, nav)
   c. **Opcional**: Deep crawling de páginas de contacto internas
   d. `query_gemini_extract(client, text, url)` → JSON estructurado
4. **Export**: Guardar resultados en TXT y/o CSV

---

## Parte 2: Scripts Básicos (v1-v5)

### ¿Qué hacen estas versiones?
Estas versiones (buscar_empresas_v1.py a buscar_empresas_v5.py) **no usan IA**. Extraen datos usando:
- **Regex patterns** integrados en el HTML
- **BeautifulSoup** para parseo de páginas
- **Heurísticas** para encontrar direcciones, contactos, etc.

### Versiones y sus enfoques:

| Versión | Enfoque | Query Ejemplo | Ciudades |
|---------|---------|---------------|----------|
| **v1** | Soporte Linux Madrid | "soporte tecnico linux madrid empresas" | Solo Madrid |
| **v2** | Soporte Linux completas | Mismo + 11 ciudades | Madrid + 10 municipios |
| **v3** | Windows + Linux | "soporte tecnico windows linux {city}" | 10 municipios |
| **v4** | Servidores y sistemas | "mantenimiento soporte servidores {city}" | 10 municipios |
| **v5** | Hardware y reparación | "reparacion mantenimiento hardware {city}" | 10 municipios |

### Flujo de una versión básica (ej. v5):

```text
1. Ejecutar: python buscar_empresas_v5.py
2. Script pregunta: "Introduce los términos de búsqueda..."
3. Usuario escribe: "reparacion mantenimiento hardware informatico"
4. Script itera por ciudades: Madrid, Móstoles, Alcalá, ...
5. Para cada ciudad: DDGS.search("reparacion mantenimiento hardware {city} empresas")
6. Para cada resultado:
   - Fetch HTML de la URL
   - Extraer: nombre, emails, phones, whatsapp, address, redes, cv_forma
   - Pequeña validación heurística de dirección
7. Guardar todo en 'empresas_hardware_v5.txt'
```

### Puntos Clave de estas Versiones:

- **Sin API Key necesaria**: Funcionan completamente sin Gemini
- **Más rápidas**: No esperan respuestas de IA
- **Menos precisas**: Dependen de patrones regex que pueden fallar
- **Good para**: Extracción rápida cuando no se necesita alta precisión
- **Rate limiting**: Tienen `time.sleep(1.2)` entre peticiones para evitar bloqueos

---

## Parte 3: Scripts Profesionales con IA (PRO)

### Diferencias clave frente a versiones básicas:

| Característica | V1-V5 Básico | PRO con IA |
|----------------|--------------|-----------|
| **Extracción** | Regex + heurísticas | Gemini AI estructurada |
| **Modelo** | N/A | Gemini 2.5 Flash |
| **Configuración** | Hardcoded | Interactiva (preguntas al iniciar) |
| **Deep Crawl** | No | Sí (visita sub-páginas de contacto) |
| **Export** | Solo TXT | TXT + CSV (opcional) |
| **IA necesaria** | No | Sí (API Key de Gemini) |
| **Reintento FREE** | No aplicable | Sí (con tenacity) |

### Flujo del script PRO (empleos o empresas):

```text
1. Ejecutar script PRO
2. Interacción inicial:
   - "Introduce tu perfil o términos de empleo..."
   - "Introduce la localidad..." (default: Madrid)
   - Opcional: cobertura geográfica (solo Madrid o + municipios)
3. Búsqueda inicial con DDGS:
   - Hasta 25 resultados por consulta
   - Filtrar URLs duplicadas
4. Procesamiento en paralelo (hasta 4 trabajadores):
   - Para cada URL:
     a. fetch_html() → HTML o PORTAL_PROTEGIDO
     b. clean_html_text() → texto limpio
     c. Opcional: deep crawl de enlaces de contacto
     d. query_gemini_extract() → JSON estructurado
     e. Correcciones básicas si IA falla
5. Barra de progreso (rich) o logs en consola
6. Menú de exportación:
   - 1) Solo TXT
   - 2) Solo CSV
   - 3) Ambos formatos
7. Solicitar nombre base de archivo
8. Guardar resultados
```

### Configuración Gemini FREE (el cambio que hicimos):

Los scripts PRO ahora incluyen:

```python
import tenacity

@tenacity.retry(
    stop=tenacity.stop_after_attempt(3),
    wait=tenacity.wait_exponential(multiplier=1, min=4, max=10),
)
def query_gemini_with_retry(client, model, prompt, config):
    """Ejecuta llamada a Gemini con reautomático para cuenta free."""
    return client.models.generate_content(model=model, contents=prompt, config=config)
```

**Qué hace exactamente:**
- **3 intentos máximos** por operación fallida
- **Backoff exponencial**: espera 4s después del primer fallo, 8s después del segundo, máximo 10s
- **Detecta errores 429** (rate limit) y vuelve a intentar automáticamente
- **Log warnings** en consola para cada reintento

Esto hace que los scripts funcionen con la cuenta gratuita, que típicamente permite:
- ~1,000 solicitudes/día (varía)
- Errores 429 comunes cuando se excede levemente el límite
- Tiempo de recuperación automático sin intervención del usuario

### Modelos Gemini Compatibles:

Los scripts usan `gemini-2.5-flash` que está disponible en la cuenta free con límites razonables. Si necesitas cambiar de modelo, puedes modificar la línea:

```python
# En query_gemini_with_retry:
response = query_gemini_with_retry(client, 'gemini-2.5-flash', prompt, config)
```

Modelos alternativos (verificar disponibilidad en tu cuenta):
- `gemini-1.5-flash` (anterior, más barato)
- `gemini-1.5-pro` (más potente, límites más estrictos)

---

## Parte 4: Guía de Setup y Ejecución

### Opción A: Scripts Básicos (sin API Key)

```bash
# 1. Crear entorno virtual
python3 -m venv venv

# 2. Activarlo
source venv/bin/activate  # Windows: .\venv\Scripts\activate

# 3. Instalar dependencias
pip install requests beautifulsoup4 duckduckgo-search

# 4. Ejecutar
python buscar_empleos.py       # Para empleos básicos
python buscar_empresas_v5.py   # Para empresas básicas
```

### Opción B: Scripts PRO con Gemini AI

```bash
# 1. Crear y activar entorno virtual
python3 -m venv venv
source venv/bin/activate

# 2. Instalar dependencias completas
pip install requests beautifulsoup4 duckduckgo-search google-genai pydantic rich curl_cffi tenacity

# 3. Obtener API Key de Gemini
#    - Ve a https://aistudio.google.com/
#    - Crea una cuenta (gratis)
#    - Genera una API Key

# 4. Configurar la clave
#    Opción a): Pasarla cuando el script te lo pida al primer run
#    Opción b): Crear archivo .env con: GEMINI_API_KEY=tu_cla_aqui

# 5. Ejecutar
python buscar_empleos_pro.py    # Para empleos con IA
python buscar_empresas_pro.py   # Para empresas con IA
```

### Primera ejecución del script PRO:

Cuando ejecutes por primera vez un script PRO:

1. **Pregunta 1**: Perfil/ términos de búsqueda (ej: "programador python", default: "administrador sistemas linux")
2. **Pregunta 2**: Localidad (ej: "madrid", default: "madrid")
3. **Pregunta 3**: Cobertura geográfica:
   - Opción 1: Solo Madrid (rápido, ~10 resultados)
   - Opción 2: Madrid + 10 municipios (más completo, ~100 resultados)
4. **Pregunta 4**: Cuántas ofertas analizar (default: min(total, 10))
5. **Pregunta 5**: Formato de salida (1=TXT, 2=CSV, 3=ambos)
6. **Pregunta 6**: Nombre base de archivo (default: empleos_madrid_pro o empresas_hardware_pro)

---

## Parte 5: Personalización y Mejora

### Añadir nuevas queries o ciudades:

Los scripts básicos leen queries y ciudades del código fuente. Para añadirlas:

**En buscar_empresas_v5.py (ejemplo):**
```python
# Modificar la lista de ciudades en la función main():
ciudades = ["Madrid", "Móstoles", "Alcalá de Henares", "Fuenlabrada", "Leganés",
            "Getafe", "Alcorcón", "Torrejón de Ardoz", "Alcobendas", "Las Rozas",
            "Valencia", "Barcelona"]  # Añade nuevas ciudades

# Modificar el query si es necesario:
query = f"reparacion mantenimiento hardware informatico {ciudad} empresas"
```

### Modificar patrones de extracción:

Los patrones regex están definidos en cada función `get_company_details()` o `get_job_details()`. Para modificarlos:

```python
# Ejemplo: Cambiar patrón de teléfono
old_pattern = r'(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{2}[ -]?\d{2}[ -]?\d{2}[ -]?\d{1}'
new_pattern = r'(?:\+34|0034|34)?[ -]?\d{9}'  # Formato alternativo
```

### Añadir nuevos campos a la extracción Gemini:

Los esquemas Pydantic definen qué campos extrae la IA. Para añadir un campo:

**En buscar_empleos_pro.py:**
```python
class JobDetails(BaseModel):
    # ... campos existentes ...
    nuevo_campo: str = Field(description="Nuevo campo a extraer")
```

**En el prompt correspondiente:**
Añade instrucción en el string del prompt, por ejemplo:
```
5. Campo Adicional: Información adicional sobre el puesto.
```

---

## Parte 6: Solución de Problemas Avanzados

### Problema: "Too many requests" (límite excedido)

**Solución:** Los scripts PRO ya incluyen reintentos, pero puedes:
1. Disminuir `max_to_process` en el menú interactivo
2. Aumentar el tiempo de espera entre ejecuciones
3. Usar modo "solo búsqueda" sin deep crawling (reduce llamadas HTTP)

### Problema: "Sin resultados encontrados"

**Causas comunes:**
- DuckDuckGo bloqueando la IP temporalmente
- Queries muy específicas sin variaciones
- Todos los resultados en portales protegidos (LinkedIn, Indeed)

**Soluciones:**
- Ejecutar de nuevo después de 10-15 minutos
- Probar con queries alternativas
- Usar la versión v2 que cambia entre Bing y Google/DDG

### Problema: Formato de archivos extraños

**Solución:** Los archivos TXT usan formateo estructurado con separadores `-` * 40/60. Los CSV usan punto y coma `;` para compatibilidad Excel en español. Abre con cualquier editor de texto o Excel/Sheets.

### Problema: Errores de importación módulos

**Solución:**
```bash
# Asegúrate de tener activado el venv
source venv/bin/activate

# Instala todo de golpe
pip install -r requirements.txt  # Si existe

# O instala individualmente
pip install requests beautifulsoup4 duckduckgo-search
# Para versiones PRO:
pip install google-genai pydantic rich curl_cffi tenacity
```

---

## Resumen Rápido: ¿Qué script usar?

| Si quieres... | Usa este script |
|---------------|-----------------|
| Búsqueda rápida de empleos, sin IA | `buscar_empleos.py` |
| Búsqueda con elección motor (Bing/Google) | `buscar_empleos_v2.py` |
| Empresas básicas, sin configuración | `buscar_empresas_v5.py` |
| Empresas con IA estructurada + reintentos FREE | `buscar_empresas_pro.py` |
| Empleos con IA estructurada + reintentos FREE | `buscar_empleos_pro.py` |
| Probar funcionalidad sin instalar nada | `test_bing_direct.py` o `test_bing_ddgs.py` |

---

**¡Feliz búsquedas!** 🎯

## Apéndice: Windows

1. Instala WSL2 con `wsl --install` y trabaja desde la distro Ubuntu.
2. Para sincronizar espejos desde PowerShell, define `GITLAB_TOKEN` o `GH_TOKEN` y ejecuta el `.ps1` correspondiente en `scripts/`.
3. Comprueba el resultado con `git status` y con `git ls-remote` en ambas plataformas.


## Apéndice: Android

1. Instala Termux desde F-Droid (no desde Google Play) y ejecuta `pkg update && pkg install git openssh`.
2. Clona el repositorio y entra en él: `git clone <url> && cd <repo>`.
3. Para sincronizar espejos desde el móvil, define `GITLAB_TOKEN` o `GH_TOKEN` y ejecuta `scripts/mirror-to-gitlab.termux.sh` o `scripts/mirror-to-github.termux.sh`.
4. Verifica con `git status`, `git ls-remote` y comprobando que los cambios aparecen en la otra plataforma.


## Apéndice: versión Windows (.NET)

1. Instala el SDK de .NET 10 y abre PowerShell en `dotnet/MirrorNet`.
2. Compila con `dotnet publish -c Release -r win-x64 --self-contained false`.
3. Define `GITLAB_TOKEN` o `GH_TOKEN` y ejecuta `MirrorNet.exe --to=gitlab` o `--to=github`.
4. El programa comprueba cada código de salida de `git` y avisa si falla algo.
