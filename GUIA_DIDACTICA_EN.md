# 📚 Didactic Guide: IT Search Scripts - Madrid

## Introduction

This guide will teach you how to use, understand, and improve all the scripts in this collection for searching tech jobs and companies in Madrid.

### Goal
Automate the search for tech job offers and company profiles using:
- **DuckDuckGo Search** as the main search engine
- **Gemini AI API** (optional, with FREE compatible mode) for structured data extraction
- **BeautifulSoup + regex** for basic data extraction from visited websites

---

## Part 1: Scripts Architecture

### Layer-by-Layer Structure

All scripts follow this architecture, though some hide it for simplicity:

```
Layer 1: SEARCH (Search)
  └── DuckDuckGo API (DDGS) → Job/Company URLs

Layer 2: FETCH (Fetch)
  ├── HTTP Request with User-Agent rotation
  ├── curl_cffi (Cloudflare/WAF evasion) - PRO version
  └── classic requests - fallback

Layer 3: PARSE (Extraction)
  ├── BeautifulSoup HTML parsing
  ├── Regex patterns for emails, phones, addresses
  └── Optional: Gemini AI for advanced structuring

Layer 4: AI (Gemini) - Only PRO versions
  ├── Structured prompt engineering
  ├── Pydantic Schema for output validation
  └── JSON response parsing

Layer 5: EXPORT (Output)
  ├── Formatted TXT file
  └── CSV file (semicolon format for Excel compatibility)
```

### Complete Data Flow (PRO Version)

1. **Search**: `DDGS.text(query)` → list of results (title, body, href)
2. **Filtering**: Remove duplicates by domain, filter protected portals (LinkedIn, Indeed, etc.)
3. **Process each URL**:
   a. `fetch_html(url)` → HTML content (or "PORTAL_PROTEGIDO")
   b. `clean_html_text(html)` → clean text (removing scripts, styles, nav)
   c. **Optional**: Deep crawl of internal contact pages
   d. `query_gemini_extract(client, text, url)` → Structured JSON
4. **Export**: Save results to TXT and/or CSV

---

## Part 2: Basic Scripts (v1-v5)

### What These Versions Do
These versions (buscar_empresas_v1.py to buscar_empresas_v5.py) **do not use AI**. They extract data using:
- **Built-in regex patterns** in the HTML
- **BeautifulSoup** for page parsing
- **Heuristics** for finding addresses, contacts, etc.

### Versions and Their Focus:

| Version | Focus | Example Query | Cities |
|---------|-------|---------------|--------|
| **v1** | Linux Support Madrid | "soporte tecnico linux madrid empresas" | Only Madrid |
| **v2** | Complete Linux Support | Same + 11 cities | Madrid + 10 municipalities |
| **v3** | Windows + Linux | "soporte tecnico windows linux {city}" | 10 municipalities |
| **v4** | Servers and Systems | "mantenimiento soporte servidores {city}" | 10 municipalities |
| **v5** | Hardware and Repair | "reparacion mantenimiento hardware {city}" | 10 municipalities |

### Basic Version Flow (e.g., v5):

```text
1. Run: python buscar_empresas_v5.py
2. Script asks: "Introduce los términos de búsqueda..."
3. User types: "reparacion mantenimiento hardware informatico"
4. Script iterates through cities: Madrid, Móstoles, Alcalá, ...
5. For each city: DDGS.search("reparacion mantenimiento hardware {city} empresas")
6. For each result:
   - Fetch HTML from the URL
   - Extract: name, emails, phones, whatsapp, address, socials, cv_method
   - Heuristic address validation
7. Save everything to 'empresas_hardware_v5.txt'
```

### Key Points of These Versions:

- **No API Key needed**: Work completely without Gemini
- **Faster**: Don't wait for AI responses
- **Less precise**: Depend on regex patterns that may fail
- **Good for**: Quick extraction when high precision isn't needed
- **Rate limiting**: Have `time.sleep(1.2)` between requests to avoid blocking

---

## Part 3: Professional Scripts with AI (PRO)

### Key Differences vs. Basic Versions:

| Feature | v1-v5 Basic | PRO with AI |
|---------|-------------|-------------|
| **Extraction** | Regex + heuristics | Gemini AI structured |
| **Model** | N/A | Gemini 2.5 Flash |
| **Configuration** | Hardcoded | Interactive (questions at start) |
| **Deep Crawl** | No | Yes (visits internal contact pages) |
| **Export** | TXT only | TXT + CSV (optional) |
| **AI needed** | No | Yes (Gemini API Key) |
| **FREE retry** | Not applicable | Yes (with tenacity) |

### PRO Script Flow (jobs or companies):

```text
1. Run PRO script
2. Initial interaction:
   - "Introduce your job profile or terms..." (e.g.: "python programmer", default: "linux system administrator")
   - "Enter location..." (default: "madrid")
   - Optional: geographic coverage (only Madrid or + municipalities)
3. Initial search with DDGS:
   - Up to 25 results per query
   - Filter duplicate URLs
4. Parallel processing (up to 4 workers):
   - For each URL:
     a. fetch_html() → HTML or PORTAL_PROTEGIDO
     b. clean_html_text() → clean text
     c. Optional: deep crawl of contact links
     d. query_gemini_extract() → Structured JSON
     e. Basic corrections if AI fails
5. Progress bar (rich) or console logs
6. Export menu:
   - 1) TXT only
   - 2) CSV only
   - 3) Both formats
7. Ask for output base filename
8. Save results
```

### FREE Gemini Configuration (the change we made):

Scripts PRO now include:

```python
import tenacity

@tenacity.retry(
    stop=tenacity.stop_after_attempt(3),
    wait=tenacity.wait_exponential(multiplier=1, min=4, max=10),
)
def query_gemini_with_retry(client, model, prompt, config):
    """Runs Gemini call with retry for FREE account handling."""
    return client.models.generate_content(model=model, contents=prompt, config=config)
```

**What it does exactly:**
- **Max 3 attempts** per failed operation
- **Exponential backoff**: waits 4s after first failure, 8s after second, max 10s
- **Specifically detects 429 errors** (rate limit) and retries automatically
- **Console warnings** for each retry attempt

This makes scripts work with the free Gemini account, which typically allows:
- ~1,000 requests/day (varies by account)
- Common 429 errors when slightly exceeding limits
- Automatic recovery time without user intervention

### Compatible Gemini Models:

Scripts use `gemini-2.5-flash` available in free tier with reasonable limits. To change the model:

```python
# In query_gemini_with_retry:
response = query_gemini_with_retry(client, 'gemini-2.5-flash', prompt, config)
```

Alternative models (verify availability in your account):
- `gemini-1.5-flash` (previous, cheaper)
- `gemini-1.5-pro` (more powerful, stricter limits)

---

## Part 4: Setup and Execution Guide

### Option A: Basic Scripts (no API Key needed)

```bash
# 1. Create virtual environment
python3 -m venv venv

# 2. Activate it
source venv/bin/activate  # Windows: .\venv\Scripts\activate

# 3. Install dependencies
pip install requests beautifulsoup4 duckduckgo-search

# 4. Run
python buscar_empleos.py        # For basic job search
python buscar_empresas_v5.py    # For basic companies search
```

### Option B: PRO Scripts with Gemini AI

```bash
# 1. Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install full dependencies
pip install requests beautifulsoup4 duckduckgo-search google-genai pydantic rich curl_cffi tenacity

# 3. Get Gemini API Key
#    - Go to https://aistudio.google.com/
#    - Create a free account
#    - Generate an API Key

# 4. Configure the key
#    Option a): Enter it when the script prompts on first run
#    Option b): Create .env file with: GEMINI_API_KEY=your_key_here

# 5. Run
python buscar_empleos_pro.py    # For jobs with AI
python buscar_empresas_pro.py   # For companies with AI
```

### First run of PRO script:

When you first run a PRO script:

1. **Question 1**: Profile/ search terms (e.g.: "python programmer", default: "linux system administrator")
2. **Question 2**: Location (e.g.: "madrid", default: "madrid")
3. **Question 3**: Geographic coverage:
   - Option 1: Only Madrid (fast, ~10 results)
   - Option 2: Madrid + 10 municipalities (more complete, ~100 results)
4. **Question 4**: How many offers to analyze (default: min(total, 10))
5. **Question 5**: Output format (1=TXT, 2=CSV, 3=both)
6. **Question 6**: Output filename base (default: empleos_madrid_pro or empresas_hardware_pro)

---

## Part 5: Customization and Improvement

### Adding new queries or cities:

Basic scripts read queries and cities from source code. To add them:

**In buscar_empresas_v5.py (example):**
```python
# Modify the cities list in the main function():
ciudades = ["Madrid", "Móstoles", "Alcalá de Henares", "Fuenlabrada", "Leganés",
            "Getafe", "Alcorcón", "Torrejón de Ardoz", "Alcobendas", "Las Rozas",
            "Valencia", "Barcelona"]  # Add new cities

# Modify the query if needed:
query = f"reparacion mantenimiento hardware informatico {ciudad} empresas"
```

### Modifying extraction patterns:

Regex patterns are defined in each `get_company_details()` or `get_job_details()` function. To modify them:

```python
# Example: Change phone pattern
old_pattern = r'(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{2}[ -]?\d{2}[ -]?\d{2}[ -]?\d{1}'
new_pattern = r'(?:\+34|0034|34)?[ -]?\d{9}'  # Alternative format
```

### Adding new fields to Gemini extraction:

Pydantic schemas define what fields the AI extracts. To add a field:

**In buscar_empleos_pro.py:**
```python
class JobDetails(BaseModel):
    # ... existing fields ...
    nuevo_campo: str = Field(description="New field to extract")
```

**In the corresponding prompt:**
Add instruction in the prompt string, for example:
```
5. Additional Field: Additional information about the position.
```

---

## Part 6: Advanced Troubleshooting

### Problem: "Too many requests" (limit exceeded)

**Solution:** PRO scripts already include retries, but you can:
1. Reduce `max_to_process` in the interactive menu
2. Increase wait time between executions
3. Use "search only" mode without deep crawling (reduces HTTP calls)

### Problem: "No results found"

**Common causes:**
- DuckDuckGo temporarily blocking the IP
- Very specific queries without variations
- All results in protected portals (LinkedIn, Indeed)

**Solutions:**
- Run again after 10-15 minutes
- Try alternative query formats
- Use the v2 version that switches between Bing and Google/DDG

### Problem: Strange file formatting

**Solution:** TXT files use structured formatting with `-` * 40/60 separators. CSV files use semicolons `;` for Spanish Excel compatibility. Open with any text editor or Excel/Sheets.

### Problem: Module import errors

**Solution:**
```bash
# Make sure venv is activated
source venv/bin/activate

# Install all at once
pip install -r requirements.txt  # If it exists

# Or install individually
pip install requests beautifulsoup4 duckduckgo-search
# For PRO versions:
pip install google-genai pydantic rich curl_cffi tenacity
```

---

## Quick Summary: Which Script to Use?

| If you want... | Use this script |
|----------------|-----------------|
| Quick job search, no AI | `buscar_empleos.py` |
| Search with engine choice (Bing/Google) | `buscar_empleos_v2.py` |
| Basic companies, no config | `buscar_empresas_v5.py` |
| Companies with structured AI + FREE retries | `buscar_empresas_pro.py` |
| Jobs with structured AI + FREE retries | `buscar_empleos_pro.py` |
| Test functionality without installing | `test_bing_direct.py` or `test_bing_ddgs.py` |

---

**Happy searching!** 🎯

## Appendix: Windows

1. Install WSL2 with `wsl --install` and work from the Ubuntu distribution.
2. To sync mirrors from PowerShell, set `GITLAB_TOKEN` or `GH_TOKEN` and run the corresponding `.ps1` in `scripts/`.
3. Verify with `git status` and `git ls-remote` on both platforms.


## Appendix: Android

1. Install Termux from F-Droid (not Google Play) and run `pkg update && pkg install git openssh`.
2. Clone the repository: `git clone <url> && cd <repo>`.
3. To sync mirrors from your phone, set `GITLAB_TOKEN` or `GH_TOKEN` and run `scripts/mirror-to-gitlab.termux.sh` or `scripts/mirror-to-github.termux.sh`.
4. Verify with `git status`, `git ls-remote` and by checking the changes on the other platform.


## Appendix: Windows (.NET) version

1. Install the .NET 10 SDK and open PowerShell in `dotnet/MirrorNet`.
2. Publish with `dotnet publish -c Release -r win-x64 --self-contained false`.
3. Set `GITLAB_TOKEN` or `GH_TOKEN` and run `MirrorNet.exe --to=gitlab` or `--to=github`.
4. The program checks every `git` exit code and reports failures.
