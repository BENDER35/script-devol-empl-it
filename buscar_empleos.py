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
        # Avoid LinkedIn/Indeed direct scraping as they block heavily
        if any(site in url for site in ["linkedin.com", "indeed.com", "infojobs.net"]):
            return {
                'titulo': "Enlace a portal de empleo",
                'descripcion': "Este sitio requiere navegación manual o bloquea el scraping automático.",
                'telefono': "No disponible (Sitio protegido)",
                'correo': "No disponible (Sitio protegido)",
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
    print(f"Buscando: {query} en DuckDuckGo...")
    
    jobs = []
    general_results = []
    
    try:
        with DDGS() as ddgs:
            # Fase 1: Scraping detallado de los primeros 10
            print("Fase 1: Scraping detallado (Top 10)...")
            results = list(ddgs.text(query, max_results=10))
            for r in results:
                url = r['href']
                print(f"Analizando: {url}")
                details = get_job_details(url)
                if details:
                    if details['titulo'] == "Sin título" or "Enlace a portal" in details['titulo']:
                         details['titulo'] = r['title']
                         if details['descripcion'].startswith("Este sitio"):
                             details['descripcion'] = r['body']
                    jobs.append(details)
                time.sleep(1)
            
            # Fase 2: Búsqueda general masiva (sin scraping profundo para evitar bloqueos)
            print(f"Fase 2: Búsqueda general (Hasta 500 resultados)...")
            # Nota: Se limita a unos cientos para mayor estabilidad.
            general_results = list(ddgs.text(query, max_results=500))
            
    except Exception as e:
        print(f"Error en la búsqueda: {e}")

    output_file = 'empleos_madrid.txt'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(f"RESULTADOS DETALLADOS DE EMPLEO EN MADRID\n")
        f.write(f"="*40 + "\n\n")
        for i, job in enumerate(jobs, 1):
            f.write(f"EMPLEO #{i}\n")
            f.write(f"Título: {job['titulo']}\n")
            f.write(f"Descripción: {job['descripcion']}\n")
            f.write(f"Teléfono: {job['telefono']}\n")
            f.write(f"Correo: {job['correo']}\n")
            f.write(f"Redes Sociales: {job['redes_sociales']}\n")
            f.write(f"Enlace: {job['enlace']}\n")
            f.write("-" * 40 + "\n\n")
        
        f.write("\n" + "-"*60 + "\n")
        f.write("BUSQUEDA GENERAL\n")
        f.write("-"*60 + "\n\n")
        
        for i, res in enumerate(general_results, 1):
            f.write(f"RESULTADO #{i}\n")
            f.write(f"Título: {res['title']}\n")
            f.write(f"Resumen: {res['body']}\n")
            f.write(f"Enlace: {res['href']}\n")
            f.write(".\n") # Separador ligero
            
    print(f"\nSe han encontrado {len(jobs)} detallados y {len(general_results)} en la búsqueda general.")
    print(f"Resultados guardados en {output_file}")

if __name__ == "__main__":
    main()
