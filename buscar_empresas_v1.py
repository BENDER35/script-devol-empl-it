from duckduckgo_search import DDGS
import requests
from bs4 import BeautifulSoup
import re
import time
import sys

def get_company_details(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        
        # Avoid major job portals as they are not the company's own site
        job_portals = ["linkedin.com", "indeed.com", "infojobs.net", "empleo.com", "trabajo.org", "monster.es"]
        if any(site in url for site in job_portals):
            return None

        response = requests.get(url, headers=headers, timeout=12)
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Basic Info
        title = soup.title.string if soup.title else "Sin nombre"
        title = title.split('|')[0].split('-')[0].strip() # Clean company name
        
        # Email Extraction
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = list(set(re.findall(email_pattern, response.text)))
        # Filter common non-personal emails if needed
        
        # Phone and WhatsApp Extraction
        phone_pattern = r'(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{2}[ -]?\d{2}[ -]?\d{2}[ -]?\d{1}|(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{3}[ -]?\d{3}'
        phones = list(set(re.findall(phone_pattern, response.text)))
        
        whatsapp = "No encontrado"
        if "whatsapp" in response.text.lower() or "wa.me" in response.text.lower():
            # Try to find a mobile number (starting with 6 or 7)
            mobile_phones = [p for p in phones if p.strip().replace(' ', '').replace('-', '').startswith(('6', '7', '+346', '+347'))]
            if mobile_phones:
                whatsapp = mobile_phones[0]
            else:
                whatsapp = "Mencionado (ver web)"

        # Address Extraction (Heuristic)
        address = "No encontrada"
        address_keywords = ["Calle", "C/", "Avenida", "Avda", "Plaza", "Paseo", "Pº", "Carretera", "Ctra"]
        for keyword in address_keywords:
            element = soup.find(string=re.compile(f"{keyword}.*Madrid", re.IGNORECASE))
            if element:
                address = element.strip()
                break
        
        if address == "No encontrada":
            # Search in footer or contact section
            footer = soup.find('footer')
            if footer:
                for keyword in address_keywords:
                    element = footer.find(string=re.compile(keyword, re.IGNORECASE))
                    if element:
                        address = element.strip()
                        break

        # Social Media
        social_domains = ['linkedin.com', 'twitter.com', 'x.com', 'facebook.com', 'instagram.com', 'youtube.com']
        social_links = []
        for a in soup.find_all('a', href=True):
            if any(domain in a['href'] for domain in social_domains):
                social_links.append(a['href'])
        social_links = list(set(social_links))

        # CV Submission Method
        cv_method = []
        cv_keywords = ["trabaja", "empleo", "career", "curriculum", "cv", "unete"]
        if any(kw in response.text.lower() for kw in cv_keywords):
            cv_method.append("Página Web (Sección Empleo)")
        if emails:
            cv_method.append(f"Correo Electrónico ({emails[0]})")
        if whatsapp != "No encontrado":
            cv_method.append(f"WhatsApp ({whatsapp})")
        
        return {
            'nombre': title,
            'direccion': address[:200],
            'correo': ", ".join(emails) if emails else "No encontrado",
            'whatsapp': whatsapp,
            'redes_sociales': ", ".join(social_links) if social_links else "No encontrado",
            'cv_forma': " / ".join(cv_method) if cv_method else "Ver página web",
            'enlace': url
        }
    except Exception:
        return None

def main():
    # Diversas queries para cubrir más terreno
    queries = [
        "soporte tecnico linux madrid empresas",
        "mantenimiento informatico linux madrid",
        "servicios it linux madrid contacto",
        "consultoria linux madrid"
    ]
    
    print("--- BUSCADOR DE EMPRESAS LINUX MADRID (V1) ---")
    
    companies = []
    seen_urls = set()
    
    with DDGS() as ddgs:
        for query in queries:
            print(f"Buscando: {query}...")
            try:
                # Usar región es-es para mejores resultados locales
                results = list(ddgs.text(query, region='es-es', safesearch='off', max_results=15))
                for r in results:
                    url = r['href']
                    domain = url.split('//')[-1].split('/')[0]
                    if domain in seen_urls: continue
                    seen_urls.add(domain)
                    
                    print(f"  Analizando: {url}")
                    details = get_company_details(url)
                    if details:
                        # Si no se encontró dirección, usar el snippet del buscador como pista
                        if details['direccion'] == "No encontrada" and "Madrid" in r['body']:
                            details['direccion'] = f"Pista: {r['body'][:100]}..."
                        companies.append(details)
                    time.sleep(1.5) 
            except Exception as e:
                print(f"Error en query '{query}': {e}")

    output_file = 'empresas_linux_madrid_v1.txt'
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("LISTADO DE EMPRESAS DE SOPORTE LINUX EN MADRID (V1)\n")
        f.write("="*60 + "\n\n")
        
        for i, comp in enumerate(companies, 1):
            f.write(f"EMPRESA #{i}\n")
            f.write(f"Nombre: {comp['nombre']}\n")
            f.write(f"Dirección: {comp['direccion']}\n")
            f.write(f"Correo: {comp['correo']}\n")
            f.write(f"WhatsApp: {comp['whatsapp']}\n")
            f.write(f"Redes Sociales: {comp['redes_sociales']}\n")
            f.write(f"Forma de envío CV: {comp['cv_forma']}\n")
            f.write(f"Sitio Web: {comp['enlace']}\n")
            f.write("-" * 40 + "\n\n")
            
    print(f"\nFinalizado. Se han encontrado {len(companies)} empresas.")
    print(f"Resultados guardados en {output_file}")

if __name__ == "__main__":
    main()
