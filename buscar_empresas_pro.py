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
            # Eliminar argumentos de estilo si los hay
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
# 1. ESQUEMA DE DATOS PARA GEMINI API
# ==========================================
class CompanyDetails(BaseModel):
    nombre: str = Field(description="Nombre limpio y comercial de la empresa (ej. 'Soporte Informático Madrid' en lugar de 'Inicio - Reparaciones S.L.').")
    direccion: str = Field(description="Dirección física completa de la empresa. Debe incluir calle/avenida, código postal y localidad de Madrid o alrededores si están disponibles. Si no hay dirección física, poner 'No disponible'.")
    correo: str = Field(description="Una o varias direcciones de correo electrónico encontradas en la web. Separadas por comas. Si no se encuentra, poner 'No disponible'.")
    telefono: str = Field(description="Número de teléfono de contacto (fijo o móvil) de la empresa. Separados por comas. Si no hay, poner 'No disponible'.")
    whatsapp: str = Field(description="Número de WhatsApp o móvil para contacto directo si se menciona o si se detecta un móvil (empieza por 6 o 7). Si no se encuentra, poner 'No disponible'.")
    redes_sociales: str = Field(description="Enlaces a perfiles de redes sociales de la empresa (LinkedIn, Facebook, Instagram, Twitter/X, YouTube). Separados por comas. Si no hay, usar 'No disponible'.")
    cv_forma: str = Field(description="Método recomendado de envío de CV o contacto para empleo según la página web (ej. 'Formulario web en /trabaja-con-nosotros', 'Enviar correo a info@...', 'Menciona WhatsApp', o 'No disponible').")
    resumen_actividad: str = Field(description="Breve descripción (máximo 150 caracteres) de los servicios que ofrece la empresa.")

# ==========================================
# 2. CONFIGURACIÓN E INICIALIZACIÓN DE GEMINI
# ==========================================
def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    
    if not api_key:
        console.print("[bold yellow]⚠️ No se detectó GEMINI_API_KEY en las variables de entorno o archivo .env.[/bold yellow]")
        save_key = Confirm.ask("¿Deseas ingresar la clave ahora y guardarla en tu archivo .env para futuras ejecuciones?")
        if save_key:
            api_key = Prompt.ask("Introduce tu GEMINI_API_KEY (la clave se mantendrá segura de forma local)").strip()
            if api_key:
                # Escribir o actualizar la clave en el archivo .env local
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
        # Inicializar el SDK de GenAI oficial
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
    
    # Excluir sitios conocidos de ofertas de empleo y directorios masivos
    excluded_sites = ["linkedin.com", "indeed.com", "infojobs.net", "empleo.com", "trabajo.org", 
                      "monster.es", "yelp.es", "paginasamarillas.es", "milanuncios.com", "facebook.com", "instagram.com"]
    if any(site in url.lower() for site in excluded_sites):
        return None

    # Intentar con curl_cffi (impersonate chrome) para saltar Cloudflare/WAF
    if requests_cffi:
        try:
            response = requests_cffi.get(url, headers=headers, timeout=12, impersonate="chrome120")
            if response.status_code == 200:
                return response.text
        except Exception:
            pass  # Fallback a requests
            
    # Fallback con requests clásico
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return response.text
    except Exception:
        pass
    return None

def clean_html_text(html_content):
    """Limpia el código HTML extrayendo solo el texto útil para ahorrar tokens en la API de Gemini."""
    if not html_content:
        return ""
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Eliminar scripts, estilos, cabeceras redundantes y menús de navegación largos
    for element in soup(["script", "style", "nav", "footer", "head", "title"]):
        element.decompose()
        
    # Obtener el texto estructurado
    text = soup.get_text(separator='\n')
    
    # Limpiar espacios en blanco excesivos y líneas vacías
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    cleaned_text = "\n".join(lines)
    
    # Limitar texto de forma prudencial para ahorrar tokens (máximo 8000 caracteres)
    return cleaned_text[:8000]

# ==========================================
# 4. MOTOR DE DEEP CRAWLING (RASTREO PROFUNDO)
# ==========================================
def extract_internal_contact_links(html_content, base_url):
    """Encuentra enlaces a secciones de contacto, aviso legal o empleo en el mismo dominio."""
    if not html_content:
        return []
    soup = BeautifulSoup(html_content, 'html.parser')
    contact_keywords = ['contacto', 'contact', 'legal', 'nosotros', 'quienes', 'sobre', 
                        'about', 'privacy', 'privacidad', 'empleo', 'trabaja', 'unete', 'cv']
    
    links = []
    base_domain = get_clean_domain(base_url)
    
    for a in soup.find_all('a', href=True):
        href = a['href']
        text = a.get_text().lower()
        
        # Evaluar si el enlace coincide con palabras clave
        if any(kw in href.lower() or kw in text for kw in contact_keywords):
            full_url = urljoin(base_url, href)
            # Asegurar que pertenece al mismo dominio de la empresa
            if get_clean_domain(full_url) == base_domain:
                links.append(full_url)
                
    return list(set(links))

# ==========================================
# 5. INTEGRACIÓN GEMINI API (EXTRACCIÓN CON IA) - CON REINTENTOS FREE
# ==========================================
def query_gemini_extract(client, combined_text, url):
    """Usa la API oficial de Gemini para extraer información estructurada a través de un esquema JSON.
    Incluye reintentos automáticos para cuenta free que maneja límites de tasa (rate limits)."""
    prompt = f"""
    Analiza el siguiente contenido extraído de la página web de una empresa ({url}) y sus secciones de contacto.
    Extrae de forma precisa toda la información de contacto y detalles corporativos solicitados.
    
    CONTENIDO DE LA WEB:
    ---
    {combined_text}
    ---
    
    REGLAS IMPORTANTES:
    1. Si no estás seguro de un dato o no aparece en el texto, coloca exactamente 'No disponible'.
    2. Nombre: Debe ser el nombre comercial corto y limpio de la empresa. Evita meter el título de la pestaña de la web completo.
    3. Dirección: Extrae la dirección física que esté en la Comunidad de Madrid o alrededores. Si hay varias sucursales, quédate con la principal.
    4. Teléfono: Encuentra números telefónicos. Si detectas uno que comience con 6 o 7, colócalo en 'whatsapp' si corresponde, además de listarlo en teléfonos.
    5. Forma de CV: Identifica si explican cómo mandar el CV (ej. "Rellenar formulario en la sección de empleo" o "Enviar CV al correo electrónico X").
    """
    
    try:
        # Usar la función con reintentos para cuenta free (backoff exponencial)
        response = query_gemini_with_retry(client, 'gemini-2.5-flash', prompt, dict(
            response_mime_type="application/json",
            response_schema=CompanyDetails,
            temperature=0.1,  # Temperatura baja para mayor precisión y consistencia
        ))
        # Retorna el texto del JSON estructurado devuelto por Gemini
        return response.text
    except Exception as e:
        console.print(f"[bold red]  Error en la API de Gemini después de reintentos: {e}[/bold red]")
        return None

# ==========================================
# 6. FLUJO COMPLETO PARA UNA EMPRESA
# ==========================================
def process_single_company(client, url):
    """Descarga e investiga en profundidad una empresa (Home + Contacto) y extrae sus datos mediante Gemini."""
    try:
        # 1. Obtener página principal (Home)
        home_html = fetch_html(url)
        if not home_html:
            return None
            
        home_text = clean_html_text(home_html)
        combined_text = f"[PÁGINA PRINCIPAL]\n{home_text}\n"
        
        # 2. Deep Crawling: Buscar páginas de contacto / aviso legal / empleo
        contact_links = extract_internal_contact_links(home_html, url)
        
        # Visitar hasta 2 páginas de contacto seleccionadas estratégicamente
        # Priorizar páginas de "contacto", "empleo" o "aviso-legal"
        prioritized_links = sorted(
            contact_links, 
            key=lambda link: 0 if any(kw in link.lower() for kw in ['contacto', 'contact']) 
            else 1 if any(kw in link.lower() for kw in ['empleo', 'trabaja', 'cv']) 
            else 2
        )
        
        for c_link in prioritized_links[:2]:
            sub_html = fetch_html(c_link)
            if sub_html:
                sub_text = clean_html_text(sub_html)
                combined_text += f"\n[SUBPÁGINA: {c_link}]\n{sub_text}\n"
                
        # 3. Usar Gemini para extraer los datos de forma inteligente y estructurada
        json_output = query_gemini_extract(client, combined_text, url)
        if not json_output:
            return None
            
        # Parsear la salida JSON usando Pydantic para asegurar tipos
        import json
        data_dict = json.loads(json_output)
        
        # Agregar enlace original
        data_dict['enlace'] = url
        return data_dict
    except Exception as e:
        # Evitar caídas del script global por fallos en una sola URL
        return None

# ==========================================
# 7. EXPORTACIÓN DE RESULTADOS
# ==========================================
def export_results(companies, format_choice, output_filename_base):
    """Guarda los resultados en TXT, CSV o ambos según el formato seleccionado por el usuario."""
    saved_files = []
    
    # Guardar en TXT
    if format_choice in ['1', '3']:
        txt_filename = f"{output_filename_base}.txt"
        try:
            with open(txt_filename, 'w', encoding='utf-8') as f:
                f.write("BÚSQUEDA AVANZADA DE EMPRESAS Y CONTACTOS CON INTELIGENCIA ARTIFICIAL (GEMINI)\n")
                f.write("=" * 80 + "\n\n")
                for i, comp in enumerate(companies, 1):
                    f.write(f"EMPRESA #{i}\n")
                    f.write(f"Nombre Comercial:  {comp.get('nombre', 'No disponible')}\n")
                    f.write(f"Dirección Física:  {comp.get('direccion', 'No disponible')}\n")
                    f.write(f"Correo Electrónico: {comp.get('correo', 'No disponible')}\n")
                    f.write(f"Teléfono(s):       {comp.get('telefono', 'No disponible')}\n")
                    f.write(f"WhatsApp / Móvil:  {comp.get('whatsapp', 'No disponible')}\n")
                    f.write(f"Redes Sociales:    {comp.get('redes_sociales', 'No disponible')}\n")
                    f.write(f"Forma de Envío CV:  {comp.get('cv_forma', 'No disponible')}\n")
                    f.write(f"Resumen Actividad: {comp.get('resumen_actividad', 'No disponible')}\n")
                    f.write(f"Sitio Web Directo: {comp.get('enlace', 'No disponible')}\n")
                    f.write("-" * 80 + "\n\n")
            saved_files.append(txt_filename)
        except Exception as e:
            console.print(f"[bold red]❌ Error al exportar a TXT: {e}[/bold red]")

    # Guardar en CSV
    if format_choice in ['2', '3']:
        csv_filename = f"{output_filename_base}.csv"
        try:
            fieldnames = ['nombre', 'direccion', 'correo', 'telefono', 'whatsapp', 'redes_sociales', 'cv_forma', 'resumen_actividad', 'enlace']
            with open(csv_filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=';') # Usar punto y coma para compatibilidad directa con Excel en España
                writer.writeheader()
                for comp in companies:
                    # Asegurar que todas las llaves existan
                    row = {field: comp.get(field, 'No disponible') for field in fieldnames}
                    writer.writerow(row)
            saved_files.append(csv_filename)
        except Exception as e:
            console.print(f"[bold red]❌ Error al exportar a CSV: {e}[/bold red]")
            
    return saved_files

# ==========================================
# 8. FUNCIÓN PRINCIPAL Y MENÚ DE EJECUCIÓN
# ==========================================
def main():
    console.print(Panel.fit(
        "[bold green]🚀 BUSCADOR DE EMPRESAS INTELIGENTE CON GEMINI 2.5 API[/bold green]\n"
        "[cyan]Deep Crawling • Evasión de Bloqueos • Exportación TXT/CSV • Multihilo[/cyan]",
        border_style="green"
    ))
    
    # Validar e inicializar cliente de Gemini API
    client = get_gemini_client()
    
    # Configuración de búsqueda interactiva
    query_base = Prompt.ask("Introduce los términos de búsqueda (ej. 'reparacion mantenimiento hardware informatico')", default="reparacion mantenimiento hardware informatico")
    
    console.print("\n[bold]Selecciona la cobertura geográfica de la búsqueda:[/bold]")
    console.print("1) Solo Madrid ciudad (Búsqueda rápida - ~10 resultados)")
    console.print("2) Madrid y Alrededores (Búsqueda masiva en 10 municipios principales - ~100 resultados)")
    geo_choice = Prompt.ask("Elige una opción", choices=['1', '2'], default='1')
    
    ciudades = ["Madrid"]
    if geo_choice == '2':
        ciudades = ["Madrid", "Móstoles", "Alcalá de Henares", "Fuenlabrada", "Leganés", 
                    "Getafe", "Alcorcón", "Torrejón de Ardoz", "Alcobendas", "Las Rozas"]
                    
    console.print(f"\n[bold green]🔍 Iniciando recolección de URLs a través de DuckDuckGo Search...[/bold green]")
    
    seen_urls = set()
    collected_urls = []
    
    with DDGS() as ddgs:
        for ciudad in ciudades:
            query = f"{query_base} {ciudad} empresas"
            console.print(f"  Buscando en [cyan]{ciudad}[/cyan]: '{query}'...")
            try:
                # Scrapear hasta 10 enlaces por ciudad
                results = list(ddgs.text(query, region='es-es', safesearch='off', max_results=10))
                for r in results:
                    url = r['href']
                    domain = get_clean_domain(url)
                    if domain not in seen_urls:
                        seen_urls.add(domain)
                        collected_urls.append(url)
            except Exception as e:
                console.print(f"  [bold red]⚠️ Error al buscar en {ciudad}: {e}[/bold red]")
            time.sleep(1) # Pequeña pausa para respetar límites del buscador
            
    total_urls = len(collected_urls)
    console.print(f"\n[bold green]🎯 Se han recopilado {total_urls} URLs únicas de empresas listas para analizar.[/bold green]")
    
    if total_urls == 0:
        console.print("[bold red]❌ No se encontraron URLs para procesar. Finalizando programa.[/bold red]")
        sys.exit(0)
        
    # Preguntar cuántas empresas desea analizar para no agotar la cuota de la API
    max_to_process = Prompt.ask("¿Cuántas empresas del total deseas analizar en profundidad con IA?", default=str(min(total_urls, 15)))
    try:
        max_to_process = int(max_to_process)
    except ValueError:
        max_to_process = 10
        
    urls_to_process = collected_urls[:max_to_process]
    
    console.print(f"\n[bold yellow]⚡ Iniciando Deep Crawling y Análisis IA con {max_to_process} empresas en paralelo...[/bold yellow]\n")
    
    companies_data = []
    
    # Procesar concurrentemente con barra de progreso
    if 'rich' in sys.modules:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            transient=True
        ) as progress:
            task = progress.add_task("[cyan]Analizando webs con IA...[/cyan]", total=len(urls_to_process))
            
            with ThreadPoolExecutor(max_workers=4) as executor:
                futures = {executor.submit(process_single_company, client, url): url for url in urls_to_process}
                for future in as_completed(futures):
                    url = futures[future]
                    try:
                        res = future.result()
                        if res:
                            companies_data.append(res)
                            progress.console.print(f"  [green]✅ Procesado correctamente:[/green] {res.get('nombre', url)}")
                        else:
                            progress.console.print(f"  [yellow]⚠️ Ignorado o protegido:[/yellow] {url}")
                    except Exception as e:
                        progress.console.print(f"  [red]❌ Falló análisis en:[/red] {url} - {e}")
                    progress.update(task, advance=1)
    else:
        # Fallback sin rich progress
        for i, url in enumerate(urls_to_process, 1):
            console.print(f"[{i}/{len(urls_to_process)}] Analizando: {url}...")
            res = process_single_company(client, url)
            if res:
                companies_data.append(res)
                console.print(f"  -> ✅ Extraído: {res.get('nombre')}")
            else:
                console.print(f"  -> ⚠️ Falló o protegido.")
                
    total_extracted = len(companies_data)
    console.print(f"\n[bold green]🎉 ¡Análisis completo! Se han extraído con éxito {total_extracted} perfiles de empresas.[/bold green]")
    
    if total_extracted == 0:
        console.print("[bold red]❌ No se logró extraer datos de ninguna empresa. Saliendo...[/bold red]")
        sys.exit(0)
        
    # Menú de exportación
    console.print("\n[bold]¿En qué formato deseas guardar los resultados?[/bold]")
    console.print("1) Guardar solo como archivo de texto plano (.txt)")
    console.print("2) Guardar como hoja de cálculo compatible con Excel (.csv)")
    console.print("3) Guardar en AMBOS formatos (.txt y .csv)")
    format_choice = Prompt.ask("Elige el formato", choices=['1', '2', '3'], default='3')
    
    output_base = Prompt.ask("Introduce el nombre base para los archivos de salida", default="empresas_hardware_pro")
    
    saved_files = export_results(companies_data, format_choice, output_base)
    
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
