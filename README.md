# Mirror Status
- GitHub: https://github.com/BENDER35/script_devol_empl_IT
- GitLab: https://gitlab.com/BENDER_5000/script_devol_empl_IT

This project is mirrored between GitHub and GitLab for backup and accessibility.


## Overview
Esta colección de scripts automatiza la búsqueda y extracción ofertas de empleo y empresas del sector tecnológico en Madrid, utilizando **DuckDuckGo Search** y con versiones avanzadas que integran la **API de Gemini AI** para extracción estructurada de datos.

## 📦 Available Scripts

### 1. `buscar_empleos.py` (Básico)
- Busca ofertas de "empleo informática madrid" en DuckDuckGo
- Two phases: detailed scraping (top 10) + general search (up to 500 results)
- Output: `empleos_madrid.txt`

### 2. `buscar_empleos_v2.py` (Multimotor)
- Permite elegir entre **Bing** o **Google/DDG** al iniciar
- Output: `empleos_madrid_bing.txt` o `empleos_madrid_google_ddg.txt`
- Instructions: See `INSTRUCCIONES_BING.md`

### 3. `buscar_empleos_pro.py` (Profesional con IA) ✨ **NEW**
- **Características principales:**
  - Interacción interactiva: define tu perfil y localidad
  - Procesamiento paralelo con ThreadPoolExecutor
  - **Integración con Gemini AI 2.5 Flash** para extracción estructurada
  - Manejo de reintentos para cuenta **FREE** (con backoff exponencial)
  - Exporta a **TXT**, **CSV** o **ambos formatos**
- Output: `empleos_madrid_pro.txt` y/o `empleos_madrid_pro.csv`
- **Cambio clave para cuenta FREE:** Añadido `tenacity` para reintentos automáticos ante límites de tasa

### 4. `buscar_empresas_v1.py` - `buscar_empresas_v5.py` (Empresas)
- Versiones evolutivas desde soporte Linux hasta hardware
- Extrae: nombre, dirección, email, WhatsApp, redes sociales, forma de CV
- Outputs variados por versión (ej. `empresas_hardware_v5.txt`)

### 5. `buscar_empresas_pro.py` (Profesional con IA - Empresas) ✨ **NEW**
- **Características principales:**
  - Búsqueda por términos y cobertura geográfica (solo Madrid o Madrid + 10 municipios)
  - **Deep crawling:** visita páginas de contacto, aviso legal, empleo dentro del dominio
  - Gemini IA para datos estructurados: nombre, dirección, emails, teléfonos, WhatsApp, redes, forma CV, resumen actividad
  - Manejo de reintentos para cuenta FREE
  - Exporta a TXT y/o CSV
- Output: `empresas_hardware_pro.txt` y/o `.csv`

### 6. `test_bing_direct.py` & `test_bing_ddgs.py`
- Tests simples de integración con Bing/DuckDuckGo

## ⚙️ Requisitos Previos

### Instalación Básica (scripts v1-v5, buscar_empleos_v2):
```bash
# Crear y activar entorno virtual
python3 -m venv venv
source venv/bin/activate

# Instalar dependencias
pip install requests beautifulsoup4 duckduckgo-search
```

### Instalación para Scripts "PRO" (con Gemini AI):
```bash
# Activar venv ya creado
source venv/bin/activate

# Instalar dependencias adicionales
pip install google-genai pydantic rich curl_cffi

# Opcional: para reintentos (ya incluido en los scripts)
pip install tenacity
```

### Configuración API Key de Gemini:
1. Obtén tu clave en [Google AI Studio](https://aistudio.google.com/)
2. Copiarla al archivo `.env` o ingresarla cuando el script lo pida
3. El script la guardará automáticamente para futuras ejecuciones

## 📁 Estructura de la Carpeta
```
script_devol_empl_IT/
├── venv/                   # Entorno virtual Python
├── .env                    # API Key de Gemini (opcional)
├── INSTRUCCIONES_BING.md   # Instrucciones Bing/Google
├── INSTRUCCIONES_DDGS.md   # Instrucciones DuckDuckGo
├── test_bing_direct.py     # Test búsqueda directa Bing
├── test_bing_ddgs.py       # Test DDGS con backend Bing
├── buscar_empleos.py       # Básico empleo
├── buscar_empleos_v2.py    # Multimotor Bing/Google
├── buscar_empleos_pro.py   # PRO con IA y reintentos FREE
├── buscar_empresas_v1.py   # Empresas V1 (Linux Madrid)
├── buscar_empresas_v2.py   # Empresas V2 (Linux + alrededores)
├── buscar_empresas_v3.py   # Empresas V3 (Windows + Linux)
├── buscar_empresas_v4.py   # Empresas V4 (Servidores)
├── buscar_empresas_v5.py   # Empresas V5 (Hardware)
├── buscar_empresas_pro.py  # PRO Empresas con IA y reintentos FREE
└── [archivos de salida *.txt *.csv]
```

## 🆓 ¿Por qué la cuenta FREE de Gemini funciona ahora?
Los scripts incluyen **lógica de reintentos automáticos** con `tenacity` que:
- Intenta hasta 3 veces por operación fallida
- Usa backoff exponencial: 4s → 8s → 10s (máximo)
- Detecta específicamente errores de tasa (429) y límites de quota
- Evita bloqueos inmediatos esperando entre intentos

Esto hace que los scripts sean compatibles con la cuenta gratuita, que tiene límites más estrictos que la versión pay-as-you-go.

## 🔧 Solución de Problemas Comunes
- **Error: "No se detectó GEMINI_API_KEY"**: Ejecuta el script una vez y entrará la clave, o agríala manualmente al archivo `.env`
- **Script se detiene prematuremente**: Verifica tu conexión internet; los scripts tienen reintentos pero pueden fallar si hay problemas de red persistentes
- **Pocos resultados**: DuckDuckGo a veces limita resultados por IP; intenta nuevamente después de unos minutos

## 📜 Licencia
Estos scripts son para uso educativo y personal. Respeta los términos de servicio de los sitios web consultados.

## Uso en Windows

- **WSL2 (recomendado):** `wsl --install`, después abre Ubuntu y ejecuta los scripts `.sh` como en Linux.
- **PowerShell nativo:** los scripts de espejo tienen versión `.ps1` en `scripts/`:

```powershell
$env:GITLAB_TOKEN = "tu-token-de-gitlab"
.\scripts\mirror-to-gitlab.ps1
$env:GH_TOKEN = "tu-token-de-github"
.\scripts\mirror-to-github.ps1
```

- Si el script principal solo existe en Bash, ejecútalo desde WSL o Git Bash.


## Uso en Android

- **Termux (recomendado):** instala Termux desde F-Droid y ejecuta `pkg update && pkg install git openssh`; después clona el repositorio con `git clone <url>`.
- **Scripts de espejo para Termux:** están en `scripts/` con el sufijo `.termux.sh`:

```bash
export GITLAB_TOKEN="tu-token-de-gitlab"
./scripts/mirror-to-gitlab.termux.sh
export GH_TOKEN="tu-token-de-github"
./scripts/mirror-to-github.termux.sh
```

- Los scripts `.sh` originales también funcionan en Termux. Si alguna herramienta requiere escritorio, usa `proot-distro install ubuntu`.


## Versión Windows (.NET)

El espejo también está implementado en C#/.NET 10 en `dotnet/MirrorNet`:

```powershell
cd dotnet\MirrorNet
dotnet publish -c Release -r win-x64 --self-contained false
$env:GITLAB_TOKEN = "tu-token-de-gitlab"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=gitlab
$env:GH_TOKEN = "tu-token-de-github"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=github
```

Los repositorios de destino ya vienen configurados en `mirror.json`; también puedes indicarlos con `--repo=owner/name.git`.

<!-- PLATAFORMAS:INICIO -->
## Plataformas: Windows · Android (APK) · Termux y espejo GitHub <-> GitLab

| Plataforma | Versión en este repo | Uso |
|---|---|---|
| Linux | Programa principal del repo (`buscar_empleos.py`) | Ejecuta el programa como indica el README principal |
| Windows | `windows/script-devol-empl-it.cmd` / `windows/script-devol-empl-it.ps1` | `powershell -ExecutionPolicy Bypass -File windows\script-devol-empl-it.ps1 --list` · `windows\script-devol-empl-it.cmd` |
| Android (APK) | `android/script-devol-empl-it.apk` (WebView + puente a Termux) | Instala el APK y pulsa «Ejecutar en Termux» (requiere Termux de F-Droid) |
| Termux | `termux/script-devol-empl-it.sh` | `bash termux/script-devol-empl-it.sh --install` · `bash termux/script-devol-empl-it.sh --list` · `bash termux/script-devol-empl-it.sh --run 1` |

- **Espejo bidireccional automático:** GitHub: https://github.com/BENDER35/script-devol-empl-it · GitLab: https://gitlab.com/BENDER_5000/script-devol-empl-it
- GitLab → GitHub: *push mirror* nativo de GitLab (Settings → Repository → Mirroring) + respaldo `mirror-pull-gitlab.yml`.
- GitHub → GitLab: workflow `mirror-to-gitlab.yml` + `scripts/mirror.sh --to gitlab` (sin `--force`; si diverge, avisa).
- Verificar sin escribir: `bash scripts/mirror.sh --to gitlab --verify` y `bash scripts/mirror.sh --to github --verify`.
- Detalle completo y comandos de compilación: [`PLATAFORMAS.md`](PLATAFORMAS.md).
<!-- PLATAFORMAS:FIN -->
