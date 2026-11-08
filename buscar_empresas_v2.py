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
        
        # Protected or portal sites
        excluded_sites = ["linkedin.com", "indeed.com", "infojobs.net", "empleo.com", "trabajo.org", "monster.es", "yelp.es", "paginasamarillas.es"]
        if any(site in url for site in excluded_sites):
            return None

        response = requests.get(url, headers=headers, timeout=12)
        if response.status_code != 200:
            return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Company Name
        title = soup.title.string if soup.title else "Sin nombre"
        title = title.split('|')[0].split('-')[0].split(':')[0].strip()
        
        # Email Extraction
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = list(set(re.findall(email_pattern, response.text)))
        
        # Phone and WhatsApp
        phone_pattern = r'(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{2}[ -]?\d{2}[ -]?\d{2}[ -]?\d{1}|(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{3}[ -]?\d{3}'
        phones = list(set(re.findall(phone_pattern, response.text)))
        
        whatsapp = "No encontrado"
        if re.search(r'whatsapp|wa\.me', response.text, re.IGNORECASE):
            mobile_phones = [p for p in phones if p.strip().replace(' ', '').replace('-', '').startswith(('6', '7', '+346', '+347'))]
            whatsapp = mobile_phones[0] if mobile_phones else "Mencionado en web"

        # Address (Heuristic)
        address = "No encontrada"
        address_keywords = ["Calle", "C/", "Avenida", "Avda", "Plaza", "Paseo", "Pº", "Carretera", "Ctra"]
        # Look for elements containing keywords and zip codes (28XXX for Madrid)
        zip_pattern = r'28\d{3}'
        
        found_address = soup.find(string=re.compile(f"({'|'.join(address_keywords)}).*{zip_pattern}", re.IGNORECASE))
        if found_address:
            address = found_address.strip()
        else:
            # Fallback to just keywords
            for keyword in address_keywords:
                element = soup.find(string=re.compile(f"{keyword}.*", re.IGNORECASE))
                if element and ("Madrid" in element or re.search(zip_pattern, element)):
                    address = element.strip()
                    break

        # Social Media
        social_domains = ['linkedin.com', 'twitter.com', 'x.com', 'facebook.com', 'instagram.com', 'youtube.com']
        social_links = []
        for a in soup.find_all('a', href=True):
            if any(domain in a['href'] for domain in social_domains):
                social_links.append(a['href'])
        social_links = list(set(social_links))

        # CV Method
        cv_method = []
        cv_keywords = ["trabaja", "empleo", "career", "curriculum", "cv", "unete", "vacantes"]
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
    print("--- BUSCADOR DE EMPRESAS LINUX MADRID & CIUDADES (V2) ---")
    
    ciudades = ["Madrid", "Móstoles", "Alcalá de Henares", "Fuenlabrada", "Leganés", "Getafe", "Alcorcón", "Torrejón de Ardoz", "Parla", "Alcobendas", "Las Rozas"]
    
    companies = []
    seen_urls = set()
    
    with DDGS() as ddgs:
        for ciudad in ciudades:
            query = f"soporte tecnico linux {ciudad} empresas"
            print(f"\nBuscando en {ciudad}: '{query}'...")
            try:
                # Usar región es-es para mejores resultados locales
                results = list(ddgs.text(query, region='es-es', safesearch='off', max_results=8))
                for r in results:
                    url = r['href']
                    domain = url.split('//')[-1].split('/')[0]
                    if domain in seen_urls: continue
                    seen_urls.add(domain)
                    
                    print(f"  Analizando: {url}")
                    details = get_company_details(url)
                    if details:
                        # Fallback de dirección con el snippet del buscador
                        if details['direccion'] == "No encontrada" and (ciudad in r['body'] or "Madrid" in r['body']):
                            details['direccion'] = f"Pista: {r['body'][:120]}..."
                        companies.append(details)
                    time.sleep(1.2)
            except Exception as e:
                print(f"  Error en {ciudad}: {e}")

    filename = 'empresas_linux_madrid_completo_v2.txt'
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("LISTADO COMPLETO DE EMPRESAS DE SOPORTE LINUX (MADRID Y ALREDEDORES)\n")
        f.write("="*70 + "\n\n")
        
        for i, comp in enumerate(companies, 1):
            f.write(f"EMPRESA #{i}\n")
            f.write(f"Nombre: {comp['nombre']}\n")
            f.write(f"Dirección: {comp['direccion']}\n")
            f.write(f"Correo: {comp['correo']}\n")
            f.write(f"WhatsApp: {comp['whatsapp']}\n")
            f.write(f"Redes Sociales: {comp['redes_sociales']}\n")
            f.write(f"Forma de envío CV: {comp['cv_forma']}\n")
            f.write(f"Sitio Web: {comp['enlace']}\n")
            f.write("-" * 50 + "\n\n")
            
    print(f"\nFinalizado. Total empresas encontradas: {len(companies)}")
    print(f"Resultados guardados en '{filename}'")

if __name__ == "__main__":
    main()
