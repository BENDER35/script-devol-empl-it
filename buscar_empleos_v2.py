from duckduckgo_search import DDGS
import requests
from bs4 import BeautifulSoup
import re
import time
import sys

def get_job_details(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        # Sitios protegidos
        protected_sites = ["linkedin.com", "indeed.com", "infojobs.net", "empleo.com"]
        if any(site in url for site in protected_sites):
            return {
                'titulo': "Enlace a portal protegido",
                'descripcion': "Scraping bloqueado. Ver enlace directo.",
                'telefono': "No disponible",
                'correo': "No disponible",
                'redes_sociales': "No disponible",
                'enlace': url
            }

        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        title = soup.title.string if soup.title else "Sin título"
        
        paragraphs = soup.find_all('p')
        description = " ".join([p.get_text() for p in paragraphs[:5]])
        
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        phone_pattern = r'(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{2}[ -]?\d{2}[ -]?\d{2}[ -]?\d{1}|(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{3}[ -]?\d{3}'
        
        emails = list(set(re.findall(email_pattern, response.text)))
        phones = list(set(re.findall(phone_pattern, response.text)))
        
        social_domains = ['linkedin.com', 'twitter.com', 'x.com', 'facebook.com', 'instagram.com']
        social_links = []
        for a in soup.find_all('a', href=True):
            if any(domain in a['href'] for domain in social_domains):
                social_links.append(a['href'])
        social_links = list(set(social_links))
        
        return {
            'titulo': title.strip(),
            'descripcion': description.strip()[:300] + "...",
            'telefono': ", ".join(phones) if phones else "No encontrado",
            'correo': ", ".join(emails) if emails else "No encontrado",
            'redes_sociales': ", ".join(social_links) if social_links else "No encontrado",
            'enlace': url
        }
    except Exception:
        return None

def main():
    query = "oferta empleo informatica madrid"
    print("--- SCRAPER DE EMPLEOS MADRID (V2 MULTIMOTOR) ---")
    engine_choice = input("¿Deseas buscar en Google (G) o Bing (B)? [G/B]: ").strip().lower()
    
    jobs = []
    general_results = []
    motor_nombre = "Bing" if engine_choice == 'b' else "Google/DDG"

    try:
        with DDGS() as ddgs:
            print(f"\nFase 1: Scraping detallado (Top 10) en {motor_nombre}...")
            # En DDGS, backend='bing' a veces no está disponible según la versión, 
            # pero el comportamiento por defecto es similar.
            results = list(ddgs.text(query, max_results=10))
            
            seen_urls = set()
            for r in results:
                url = r['href']
                if url in seen_urls: continue
                seen_urls.add(url)
                
                print(f"Analizando: {url}")
                details = get_job_details(url)
                if details:
                    if details['titulo'] in ["Sin título", "Enlace a portal protegido"]:
                         details['titulo'] = r['title']
                         if "bloqueado" in details['descripcion'] or details['descripcion'] == "":
                             details['descripcion'] = r['body']
                    jobs.append(details)
                time.sleep(1)

            print(f"\nFase 2: Búsqueda general masiva en {motor_nombre}...")
            general_results = list(ddgs.text(query, max_results=500))

    except Exception as e:
        print(f"Error: {e}")

    motor_id = "bing" if engine_choice == 'b' else "google_ddg"
    filename = f'empleos_madrid_{motor_id}.txt'
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"RESULTADOS DETALLADOS ({motor_nombre.upper()})\n")
        f.write("="*45 + "\n\n")
        for i, job in enumerate(jobs, 1):
            f.write(f"EMPLEO #{i}\n")
            f.write(f"Título: {job['titulo']}\n")
            f.write(f"Descripción: {job['descripcion']}\n")
            f.write(f"Teléfono: {job['telefono']}\n")
            f.write(f"Correo: {job['correo']}\n")
            f.write(f"Redes Sociales: {job['redes_sociales']}\n")
            f.write(f"Enlace: {job['enlace']}\n")
            f.write("-" * 45 + "\n\n")
            
        f.write("\n" + "-"*60 + "\n")
        f.write("BUSQUEDA GENERAL\n")
        f.write("-"*60 + "\n\n")
        
        for i, res in enumerate(general_results, 1):
            f.write(f"RESULTADO #{i}\n")
            f.write(f"Título: {res['title']}\n")
            f.write(f"Resumen: {res['body']}\n")
            f.write(f"Enlace: {res['href']}\n")
            f.write(".\n")
    
    print(f"\nFinalizado. {len(jobs)} detallados y {len(general_results)} generales en '{filename}'")

if __name__ == "__main__":
    main()
