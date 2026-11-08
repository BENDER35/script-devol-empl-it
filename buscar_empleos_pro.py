#!/usr/bin/env python3
import os
import re
import csv
import sys
import time
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from bs4 import BeautifulSoup
from dotenv import load_dotenv, set_key

# Intentar cargar variables de entorno desde .env
load_dotenv()

# Intentar importar librerías avanzadas y manejar fallbacks
try:
    from curl_cffi import requests as requests_cffi
except ImportError:
    requests_cffi = None

try:
    import requests
except ImportError:
    print("Error: La librería 'requests' es necesaria. Instálala ejecutando: pip install requests")
    sys.exit(1)

try:
    from duckduckgo_search import DDGS
except ImportError:
    print("Error: La librería 'duckduckgo-search' es necesaria. Instálala ejecutando: pip install duckduckgo-search")
    sys.exit(1)

try:
    from google import genai
    from pydantic import BaseModel, Field
except ImportError:
    print("Error: La librería 'google-genai' y 'pydantic' son necesarias. Instálalas ejecutando: pip install google-genai pydantic")
    sys.exit(1)

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn
    from rich.prompt import Prompt, Confirm
    console = Console()
except ImportError:
    # Fallback si rich no está instalado
    class DummyConsole:
        def print(self, *args, **kwargs):
            cleaned_args = [str(arg).replace("[bold green]", "").replace("[/bold green]", "")
                                    .replace("[bold yellow]", "").replace("[/bold yellow]", "")
                                    .replace("[bold red]", "").replace("[/bold red]", "")
                                    .replace("[cyan]", "").replace("[/cyan]", "")
                                    .replace("[magenta]", "").replace("[/magenta]", "")
                                    .replace("[green]", "").replace("[/green]", "")
                                    .replace("[blue]", "").replace("[/blue]", "")
                            for arg in args]
            print(*cleaned_args)
    console = DummyConsole()
    class Prompt:
        @staticmethod
        def ask(text, choices=None, default=None):
            val = input(f"{text} {f'({choices})' if choices else ''} [{default}]: " if default else f"{text}: ")
            if not val and default:
                return default
            return val
    class Confirm:
        @staticmethod
        def ask(text):
            val = input(f"{text} (y/n): ").strip().lower()
            return val in ['y', 'yes', 'si', 's']

# ==========================================
# 1. ESQUEMA DE DATOS PARA GEMINI API (OFERTAS)
# ==========================================
class JobDetails(BaseModel):
    titulo_oferta: str = Field(description="Título descriptivo del puesto de trabajo (ej. 'Administrador de Redes Linux', 'Técnico de Helpdesk').")
    nombre_empresa: str = Field(description="Nombre comercial de la empresa oferente. Si no se encuentra, poner 'No especificado'.")
    ubicacion: str = Field(description="Localidad o zona geográfica de trabajo en Madrid. Si se permite trabajo híbrido o remoto, indicarlo. Si no se especifica, poner 'Madrid'.")
    descripcion_puesto: str = Field(description="Breve resumen de las funciones principales y entorno tecnológico (máximo 200 caracteres).")
    salario: str = Field(description="Rango de salario anual bruto si se menciona. Si no hay información, poner 'No disponible'.")
    correo_contacto: str = Field(description="Correo electrónico directo de contacto para enviar currículums o pedir información de la oferta. Si no se detecta, poner 'No disponible'.")
    telefono_contacto: str = Field(description="Teléfono de contacto de la empresa o departamento de selección. Si no se detecta, poner 'No disponible'.")
    redes_sociales: str = Field(description="Enlaces a perfiles de redes sociales de la empresa (LinkedIn, Facebook, etc.). Separados por comas. Si no hay, usar 'No disponible'.")
    requisitos_clave: str = Field(description="Indicar los requisitos técnicos mínimos solicitados separados por comas (ej. 'Linux, Active Directory, CCNA').")

# ==========================================
# 2. CONFIGURACIÓN E INICIALIZACIÓN DE GEMINI
# ==========================================
def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        console.print("[bold yellow]⚠️ No se detectó GEMINI_API_KEY en las variables de entorno o archivo .env.[/bold yellow]")
        save_key = Confirm.ask("¿Deseas ingresar la clave ahora y guardarla en tu archivo .env para futuras ejecuciones?")
        if save_key:
            api_key = Prompt.ask("Introduce tu GEMINI_API_KEY").strip()
            if api_key:
                with open(".env", "a+", encoding="utf-8") as f:
                    pass
                set_key(".env", "GEMINI_API_KEY", api_key)
                os.environ["GEMINI_API_KEY"] = api_key
                console.print("[bold green]✅ Clave guardada correctamente en el archivo .env.[/bold green]\n")
            else:
                console.print("[bold red]❌ No se introdujo ninguna clave. El script no podrá utilizar la IA para la extracción.[/bold red]")
                sys.exit(1)
        else:
            console.print("[bold red]❌ Se requiere una API Key de Gemini para ejecutar este script avanzado.[/bold red]")
            sys.exit(1)

    try:
        client = genai.Client()
        return client
    except Exception as e:
        console.print(f"[bold red]❌ Error al inicializar el cliente de Gemini: {e}[/bold red]")
        sys.exit(1)

# ==========================================
# NUEVO: Módulo de reintentos para cuenta FREE de Gemini
# ==========================================
import tenacity

@tenacity.retry(
    stop=tenacity.stop_after_attempt(3),
    wait=tenacity.wait_exponential(multiplier=1, min=4, max=10),
    retry=tenacity.retry_if_exception_type((Exception,)),
    before_sleep=tenacity.before_sleep_log(logging.getLogger(), logging.WARNING),
)
def query_gemini_with_retry(client, model, prompt, config):
    """Ejecuta llamada a Gemini con reautomático para cuenta free (manejo de rate limits)."""
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=config,
        )
        return response
    except Exception as e:
        # En cuenta free, es común recibir errores de tasa (429) o sobrecarga
        if "429" in str(e) or "rate limit" in str(e).lower() or "quota" in str(e).lower():
            raise e  # Relanzar para que el decorator de tenacity maneje el retry
        raise e

# ==========================================
# 3. MÓDULO DE EVASIÓN DE BLOQUEOS Y DESCARGA
# ==========================================
def get_clean_domain(url):
    return urlparse(url).netloc

def fetch_html(url):
    """Realiza la petición HTTP intentando usar curl_cffi para evadir bloqueos WAF, con fallback a requests."""
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8,en-US;q=0.7',
        'Referer': 'https://www.google.com/',
        'Cache-Control': 'no-cache',
        'Connection': 'keep-alive'
    }
    
    # Portales cerrados / bloqueados masivamente
    protected_sites = ["linkedin.com", "indeed.com", "infojobs.net", "empleo.com", "trabajo.org", "monster.es"]
    if any(site in url.lower() for site in protected_sites):
        return "PORTAL_PROTEGIDO"

    if requests_cffi:
        try:
            response = requests_cffi.get(url, headers=headers, timeout=12, impersonate="chrome120")
            if response.status_code == 200:
                return response.text
        except Exception:
            pass
            
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return response.text
    except Exception:
        pass
    return None

def clean_html_text(html_content):
    """Limpia el HTML para mandar solo texto plano útil."""
    if not html_content:
        return ""
    if html_content == "PORTAL_PROTEGIDO":
        return "Portal web protegido. Scraping no permitido directamente en la web. Ver el enlace directo."
        
    soup = BeautifulSoup(html_content, 'html.parser')
    for element in soup(["script", "style", "nav", "footer", "head", "title"]):
        element.decompose()
        
    text = soup.get_text(separator='\n')
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)[:8000]

# ==========================================
# 4. DEEP CRAWLING INTERNO
# ==========================================
def extract_internal_contact_links(html_content, base_url):
    """Extrae enlaces que puedan contener datos del anunciante (contacto, aviso legal)."""
    if not html_content or html_content == "PORTAL_PROTEGIDO":
        return []
    soup = BeautifulSoup(html_content, 'html.parser')
    keywords = ['contacto', 'contact', 'legal', 'nosotros', 'quienes', 'sobre', 'about', 'cv', 'empleo']
    links = []
    base_domain = get_clean_domain(base_url)
    
    for a in soup.find_all('a', href=True):
        href = a['href']
        text = a.get_text().lower()
        if any(kw in href.lower() or kw in text for kw in keywords):
            full_url = urljoin(base_url, href)
            if get_clean_domain(full_url) == base_domain:
                links.append(full_url)
    return list(set(links))

# ==========================================
# 5. EXTRACCIÓN CON GEMINI API (con reintentos para cuenta FREE)
# ==========================================
def query_gemini_extract(client, combined_text, url, snippet_info=""):
    """Usa la API oficial de Gemini para extraer información estructurada de una oferta de empleo.
    Incluye reintentos automáticos para cuenta free que maneja límites de tasa (rate limits)."""
    prompt = f"""
    Analiza la oferta de empleo de la web ({url}) y su texto adjunto.
    Si la página está protegida, básate en el resumen inicial del buscador provisto abajo para extraer los campos clave.
    
    RESUMEN DEL BUSCADOR (Utilízalo si la web tiene poco texto o estaba bloqueada):
    {snippet_info}
    
    CONTENIDO DE LA WEB DEL EMPLEO:
    ---
    {combined_text}
    ---
    
    REGLAS IMPORTANTES:
    1. Si un dato no aparece o no estás seguro, escribe exactamente 'No disponible' (o 'No especificado' para la empresa).
    2. Titulo de la Oferta: Título limpio de la posición (ej: 'Técnico de Redes' en lugar de 'EMPLEO - Técnico de Redes Madrid Urgente').
    3. Requisitos Clave: Tecnologías, lenguajes o herramientas requeridas mencionadas (ej. 'Python, Linux, SQL').
    4. Contacto: Busca emails o teléfonos en el texto para postularse.
    """
    
    try:
        # Usar la función con reintentos para cuenta free (backoff exponencial)
        response = query_gemini_with_retry(client, 'gemini-2.5-flash', prompt, dict(
            response_mime_type="application/json",
            response_schema=JobDetails,
            temperature=0.1,
        ))
        return response.text
    except Exception as e:
        console.print(f"[bold red]  Error en la API de Gemini después de reintentos: {e}[/bold red]")
        return None

# ==========================================
# 6. PROCESAMIENTO DE UNA OFERTA
# ==========================================
def process_single_job(client, url, snippet_title, snippet_body):
    """Descarga, rastrea subpáginas y envía el resultado a Gemini."""
    snippet_info = f"Título: {snippet_title}\nResumen: {snippet_body}"
    try:
        html = fetch_html(url)
        if not html:
            # Si falla la descarga, usamos el fragmento (snippet) de DuckDuckGo para recuperar los datos
            html = "PORTAL_PROTEGIDO"
            
        home_text = clean_html_text(html)
        combined_text = f"[PÁGINA DE OFERTA DE EMPLEO]\n{home_text}\n"
        
        # Si no está protegido, intentar un leve deep crawling de contacto
        if html != "PORTAL_PROTEGIDO":
            contact_links = extract_internal_contact_links(html, url)
            prioritized_links = sorted(
                contact_links, 
                key=lambda link: 0 if any(kw in link.lower() for kw in ['contacto', 'contact']) else 1
            )
            for c_link in prioritized_links[:1]:  # Solo 1 subpágina extra para ofertas
                sub_html = fetch_html(c_link)
                if sub_html:
                    sub_text = clean_html_text(sub_html)
                    combined_text += f"\n[PÁGINA COMPLEMENTARIA: {c_link}]\n{sub_text}\n"
                    
        # Extracción Gemini
        json_output = query_gemini_extract(client, combined_text, url, snippet_info)
        if not json_output:
            return None
            
        import json
        data_dict = json.loads(json_output)
        data_dict['enlace'] = url
        
        # Correcciones básicas si la IA no pudo extraer el nombre o título
        if data_dict.get('titulo_oferta') in ['No disponible', 'No especificado', ''] and snippet_title:
            data_dict['titulo_oferta'] = snippet_title
            
        return data_dict
    except Exception:
        return None

# ==========================================
# 7. EXPORTACIÓN DE OFERTAS
# ==========================================
def export_results(jobs, format_choice, output_filename_base):
    """Guarda las ofertas recopiladas en archivos de texto, CSV o ambos."""
    saved_files = []
    
    # Guardar en TXT
    if format_choice in ['1', '3']:
        txt_filename = f"{output_filename_base}.txt"
        try:
            with open(txt_filename, 'w', encoding='utf-8') as f:
                f.write("BÚSQUEDA DE EMPLEOS DE INFORMÁTICA CON IA (GEMINI)\n")
                f.write("=" * 80 + "\n\n")
                for i, job in enumerate(jobs, 1):
                    f.write(f"OFERTA #{i}\n")
                    f.write(f"Puesto:             {job.get('titulo_oferta', 'No disponible')}\n")
                    f.write(f"Empresa:            {job.get('nombre_empresa', 'No especificado')}\n")
                    f.write(f"Ubicación:          {job.get('ubicacion', 'Madrid')}\n")
                    f.write(f"Salario:            {job.get('salario', 'No disponible')}\n")
                    f.write(f"Requisitos Clave:   {job.get('requisitos_clave', 'No disponible')}\n")
                    f.write(f"Correo de Contacto: {job.get('correo_contacto', 'No disponible')}\n")
                    f.write(f"Teléfono Contacto:  {job.get('telefono_contacto', 'No disponible')}\n")
                    f.write(f"Redes Sociales:     {job.get('redes_sociales', 'No disponible')}\n")
                    f.write(f"Descripción Breve:  {job.get('descripcion_puesto', 'No disponible')}\n")
                    f.write(f"Enlace de Oferta:   {job.get('enlace', 'No disponible')}\n")
                    f.write("-" * 80 + "\n\n")
            saved_files.append(txt_filename)
        except Exception as e:
            console.print(f"[bold red]❌ Error al exportar a TXT: {e}[/bold red]")

    # Guardar en CSV
    if format_choice in ['2', '3']:
        csv_filename = f"{output_filename_base}.csv"
        try:
            fieldnames = ['titulo_oferta', 'nombre_empresa', 'ubicacion', 'salario', 'requisitos_clave', 
                          'correo_contacto', 'telefono_contacto', 'redes_sociales', 'descripcion_puesto', 'enlace']
            with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=';') # Compatibilidad directa con Excel en español
                writer.writeheader()
                for job in jobs:
                    row = {field: job.get(field, 'No disponible') for field in fieldnames}
                    writer.writerow(row)
            saved_files.append(csv_filename)
        except Exception as e:
            console.print(f"[bold red]❌ Error al exportar a CSV: {e}[/bold red]")
            
    return saved_files

# ==========================================
# 8. PROGRAMA PRINCIPAL
# ==========================================
def main():
    console.print(Panel.fit(
        "[bold green]💼 BUSCADOR DE EMPLEOS DE INFORMÁTICA CON GEMINI 2.5 API[/bold green]\n"
        "[cyan]Extracción Estructurada • Deep Contact Crawl • Evasión de Bloqueos • TXT/CSV[/cyan]",
        border_style="green"
    ))
    
    # Validar e inicializar cliente Gemini
    client = get_gemini_client()
    
    # Búsqueda interactiva
    query_base = Prompt.ask("Introduce tu perfil o términos de empleo (ej. 'programador python', 'tecnico sistemas')", default="administrador sistemas linux")
    zona = Prompt.ask("Introduce la localidad o comunidad para la búsqueda", default="madrid")
    
    full_query = f"oferta empleo {query_base} {zona}"
    console.print(f"\n[bold green]🔍 Buscando ofertas con la consulta: '{full_query}'...[/bold green]")
    
    seen_urls = set()
    collected_results = []
    
    with DDGS() as ddgs:
        try:
            results = list(ddgs.text(full_query, region='es-es', safesearch='off', max_results=25))
            for r in results:
                url = r['href']
                if url not in seen_urls:
                    seen_urls.add(url)
                    collected_results.append(r)
        except Exception as e:
            console.print(f"[bold red]⚠️ Error al buscar en DuckDuckGo: {e}[/bold red]")
            
    total_results = len(collected_results)
    console.print(f"\n[bold green]🎯 Se han recopilado {total_results} enlaces de ofertas.[/bold green]")
    
    if total_results == 0:
        console.print("[bold red]❌ No se encontraron ofertas de empleo. Saliendo...[/bold red]")
        sys.exit(0)
        
    max_to_process = Prompt.ask("¿Cuántas ofertas de empleo deseas analizar en profundidad con IA?", default=str(min(total_results, 10)))
    try:
        max_to_process = int(max_to_process)
    except ValueError:
        max_to_process = 10
        
    jobs_to_process = collected_results[:max_to_process]
    
    console.print(f"\n[bold yellow]⚡ Iniciando Deep Crawling y Análisis IA con {max_to_process} ofertas en paralelo...[/bold yellow]\n")
    
    jobs_data = []
    
    # Procesamiento concurrente
    if 'rich' in sys.modules:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            transient=True
        ) as progress:
            task = progress.add_task("[cyan]Procesando ofertas...[/cyan]", total=len(jobs_to_process))
            
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = {
                    executor.submit(process_single_job, client, r['href'], r['title'], r['body']): r for r in jobs_to_process
                }
                for future in as_completed(futures):
                    r = futures[future]
                    try:
                        res = future.result()
                        if res:
                            jobs_data.append(res)
                            progress.console.print(f"  [green]✅ Extraído:[/green] {res.get('titulo_oferta')} en {res.get('nombre_empresa')}")
                        else:
                            progress.console.print(f"  [yellow]⚠️ Saltado (sin datos):[/yellow] {r['href']}")
                    except Exception as e:
                        progress.console.print(f"  [red]❌ Falló análisis en:[/red] {r['href']} - {e}")
                    progress.update(task, advance=1)
    else:
        for i, r in enumerate(jobs_to_process, 1):
            console.print(f"[{i}/{len(jobs_to_process)}] Analizando: {r['href']}...")
            res = process_single_job(client, r['href'], r['title'], r['body'])
            if res:
                jobs_data.append(res)
                console.print(f"  -> ✅ Extraído: {res.get('titulo_oferta')} - {res.get('nombre_empresa')}")
            else:
                console.print(f"  -> ⚠️ Saltado.")
                
    total_extracted = len(jobs_data)
    console.print(f"\n[bold green]🎉 ¡Análisis completo! Se han extraído {total_extracted} perfiles de empleo estructurados.[/bold green]")
    
    if total_extracted == 0:
        console.print("[bold red]❌ No se pudo extraer información estructurada de ninguna oferta. Saliendo...[/bold red]")
        sys.exit(0)
        
    # Menú de exportación
    console.print("\n[bold]¿En qué formato deseas guardar las ofertas de empleo?[/bold]")
    console.print("1) Guardar solo como archivo de texto (.txt)")
    console.print("2) Guardar como hoja de cálculo compatible con Excel (.csv)")
    console.print("3) Guardar en AMBOS formatos (.txt y .csv)")
    format_choice = Prompt.ask("Elige el formato", choices=['1', '2', '3'], default='3')
    
    output_base = Prompt.ask("Introduce el nombre base para los archivos de salida de empleo", default="empleos_madrid_pro")
    
    saved_files = export_results(jobs_data, format_choice, output_base)
    
    console.print("\n" + "="*50)
    console.print(f"[bold green]💾 ¡Archivos guardados con éxito![/bold green]")
    for f_path in saved_files:
        console.print(f"  📂 [cyan]{f_path}[/cyan]")
    console.print("="*50 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        console.print("\n[bold red]🛑 Proceso interrumpido por el usuario. Saliendo...[/bold red]")
        sys.exit(0)
