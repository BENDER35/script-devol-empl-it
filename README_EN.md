# 🤖 IT Jobs & Companies Search Scripts - Madrid

## Overview
This collection of scripts automates the search and extraction of tech job offers and company profiles in Madrid, using **DuckDuckGo Search** and with advanced versions that integrate the **Gemini AI API** for structured data extraction.

## 📦 Available Scripts

### 1. `buscar_empleos.py` (Basic)
- Searches for "computer job madrid" on DuckDuckGo
- Two phases: detailed scraping (top 10) + general search (up to 500 results)
- Output: `empleos_madrid.txt`

### 2. `buscar_empleos_v2.py` (Multimotor)
- Allows choosing between **Bing** or **Google/DDG** at startup
- Output: `empleos_madrid_bing.txt` or `empleos_madrid_google_ddg.txt`
- Instructions: See `INSTRUCCIONES_BING.md`

### 3. `buscar_empleos_pro.py` (Professional with AI) ✨ **NEW**
- **Key features:**
  - Interactive interaction: define your profile and location
  - Parallel processing with ThreadPoolExecutor
  - **Integration with Gemini AI 2.5 Flash** for structured extraction
  - **Free tier handling** with exponential backoff retry logic
  - Exports to **TXT**, **CSV** or **both formats**
- Output: `empleos_madrid_pro.txt` and/or `empleos_madrid_pro.csv`
- **Key FREE tier change:** Added `tenacity` for automatic retry on rate limits

### 4. `buscar_empresas_v1.py` - `buscar_empresas_v5.py` (Companies)
- Evolutionary versions from Linux support to hardware
- Extracts: name, address, email, WhatsApp, social media, CV submission method
- Output varies by version (e.g., `empresas_hardware_v5.txt`)

### 5. `buscar_empresas_pro.py` (Professional with Companies AI) ✨ **NEW**
- **Key features:**
  - Search by terms and geographic coverage (only Madrid or Madrid + 10 municipalities)
  - **Deep crawling:** visits internal contact, legal, employment pages within the domain
  - Gemini AI for structured data: name, address, emails, phones, WhatsApp, socials, CV method, activity summary
  - Free tier retry handling
  - Exports to TXT and/or CSV
- Output: `empresas_hardware_pro.txt` and/or `.csv`

### 6. `test_bing_direct.py` & `test_bing_ddgs.py`
- Simple Bing/DuckDuckGo integration tests

## ⚙️ Prerequisites

### Basic Installation (scripts v1-v5, buscar_empleos_v2):
```bash
# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\activate

# Install dependencies
pip install requests beautifulsoup4 duckduckgo-search
```

### Installation for PRO Scripts (with Gemini AI):
```bash
# Activate existing venv
source venv/bin/activate

# Install additional dependencies
pip install google-genai pydantic rich curl_cffi

# Optional: retry logic (already included in scripts)
pip install tenacity
```

### Gemini API Key Configuration:
1. Get your key at [Google AI Studio](https://aistudio.google.com/)
2. Copy it to the `.env` file or enter when the script prompts you
3. The script will automatically save it for future runs

## 📁 Folder Structure
```
script_devol_empl_IT/
├── venv/                   # Python virtual environment
├── .env                    # Optional Gemini API Key
├── INSTRUCCIONES_BING.md   # Bing/Google instructions
├── INSTRUCCIONES_DDGS.md   # DuckDuckGo instructions
├── test_bing_direct.py     # Direct Bing search test
├── test_bing_ddgs.py       # DDGS with Bing backend
├── buscar_empleos.py       # Basic job search
├── buscar_empleos_v2.py    # Multimotor Bing/Google
├── buscar_empleos_pro.py   # PRO with AI and FREE retry handling
├── buscar_empresas_v1.py   # Companies V1 (Linux Madrid)
├── buscar_empresas_v2.py   # Companies V2 (Linux + surroundings)
├── buscar_empresas_v3.py   # Companies V3 (Windows + Linux)
├── buscar_empresas_v4.py   # Companies V4 (Servers)
├── buscar_empresas_v5.py   # Companies V5 (Hardware)
├── buscar_empresas_pro.py  # PRO Companies with AI and FREE retry
└── [*.txt *.csv output files]
```

## 🆓 Why the FREE Gemini Account Works Now
Scripts include **automatic retry logic with `tenacity`** that:
- Retries up to 3 times per failed operation
- Uses exponential backoff: 4s → 8s → 10s (maximum)
- Specifically detects rate limit errors (429) and retries
- Logs warnings to console for each retry attempt

This makes scripts compatible with the free Gemini account, which has stricter rate limits than pay-as-you-go plans.

## 🔧 Common Troubleshooting
- **Error: "No GEMINI_API_KEY detected"**: Run once and enter the key, or add it manually to `.env`
- **Script stops prematurely**: Check internet connection; scripts have retries but may fail with persistent network issues
- **Few results**: DuckDuckGo sometimes limits results per IP; try again after a few minutes

## 📜 License
These scripts are for educational and personal use. Respect website terms of service.

## Windows usage

- **WSL2 (recommended):** run `wsl --install`, open Ubuntu and use the `.sh` scripts as on Linux.
- **Native PowerShell:** the mirror scripts have `.ps1` versions in `scripts/`:

```powershell
$env:GITLAB_TOKEN = "your-gitlab-token"
.\scripts\mirror-to-gitlab.ps1
$env:GH_TOKEN = "your-github-token"
.\scripts\mirror-to-github.ps1
```

- If the main script is Bash-only, run it from WSL or Git Bash.


## Android usage

- **Termux (recommended):** install Termux from F-Droid, run `pkg update && pkg install git openssh`, then clone the repository with `git clone <url>`.
- **Termux mirror scripts:** available in `scripts/` with the `.termux.sh` suffix:

```bash
export GITLAB_TOKEN="your-gitlab-token"
./scripts/mirror-to-gitlab.termux.sh
export GH_TOKEN="your-github-token"
./scripts/mirror-to-github.termux.sh
```

- The original `.sh` scripts also work in Termux. If a tool needs a desktop environment, use `proot-distro install ubuntu`.


## Windows (.NET) version

The mirror is also implemented in C#/.NET 10 under `dotnet/MirrorNet`:

```powershell
cd dotnet\MirrorNet
dotnet publish -c Release -r win-x64 --self-contained false
$env:GITLAB_TOKEN = "your-gitlab-token"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=gitlab
$env:GH_TOKEN = "your-github-token"
.\bin\Release\net10.0\win-x64\publish\MirrorNet.exe --to=github
```

Target repositories are preconfigured in `mirror.json`; you can also pass `--repo=owner/name.git`.
