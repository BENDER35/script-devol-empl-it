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
        excluded_sites = ["linkedin.com", "indeed.com", "infojobs.net", "empleo.com", "trabajo.org", "monster.es", "yelp.es", "paginasamarillas.es"]
        if any(site in url for site in excluded_sites): return None

        response = requests.get(url, headers=headers, timeout=12)
        if response.status_code != 200: return None
        
        soup = BeautifulSoup(response.text, 'html.parser')
        title = soup.title.string if soup.title else "Sin nombre"
        title = title.split('|')[0].split('-')[0].split(':')[0].strip()
        
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
        emails = list(set(re.findall(email_pattern, response.text)))
        
        phone_pattern = r'(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{2}[ -]?\d{2}[ -]?\d{2}[ -]?\d{1}|(?:\+34|0034|34)?[ -]?(?:6|7|8|9)[ -]?\d{3}[ -]?\d{3}'
        phones = list(set(re.findall(phone_pattern, response.text)))
        
        whatsapp = "No encontrado"
        if re.search(r'whatsapp|wa\.me', response.text, re.IGNORECASE):
            mobile_phones = [p for p in phones if p.strip().replace(' ', '').replace('-', '').startswith(('6', '7', '+346', '+347'))]
            whatsapp = mobile_phones[0] if mobile_phones else "Mencionado en web"

        address = "No encontrada"
        address_keywords = ["Calle", "C/", "Avenida", "Avda", "Plaza", "Paseo", "Pº", "Carretera", "Ctra"]
        zip_pattern = r'28\d{3}'
        found_address = soup.find(string=re.compile(f"({'|'.join(address_keywords)}).*{zip_pattern}", re.IGNORECASE))
        if found_address:
            address = found_address.strip()
        else:
            for keyword in address_keywords:
                element = soup.find(string=re.compile(f"{keyword}.*", re.IGNORECASE))
                if element and ("Madrid" in element or re.search(zip_pattern, element)):
                    address = element.strip()
                    break

        social_domains = ['linkedin.com', 'twitter.com', 'x.com', 'facebook.com', 'instagram.com', 'youtube.com']
        social_links = list(set([a['href'] for a in soup.find_all('a', href=True) if any(domain in a['href'] for domain in social_domains)]))

        cv_method = []
        if any(kw in response.text.lower() for kw in ["trabaja", "empleo", "career", "curriculum", "cv", "unete"]):
            cv_method.append("Página Web (Sección Empleo)")
        if emails: cv_method.append(f"Correo Electrónico ({emails[0]})")
        if whatsapp != "No encontrado": cv_method.append(f"WhatsApp ({whatsapp})")
        
        return {
            'nombre': title,
            'direccion': address[:200],
            'correo': ", ".join(emails) if emails else "No encontrado",
            'whatsapp': whatsapp,
            'redes_sociales': ", ".join(social_links) if social_links else "No encontrado",
            'cv_forma': " / ".join(cv_method) if cv_method else "Ver página web",
            'enlace': url
        }
    except Exception: return None

def main():
    print("--- BUSCADOR DE EMPRESAS SOPORTE DE SERVIDORES (V4) ---")
    ciudades = ["Madrid", "Móstoles", "Alcalá de Henares", "Fuenlabrada", "Leganés", "Getafe", "Alcorcón", "Torrejón de Ardoz", "Alcobendas", "Las Rozas"]
    companies = []
    seen_urls = set()
    
    with DDGS() as ddgs:
        for ciudad in ciudades:
            query = f"mantenimiento soporte servidores sistemas {ciudad} empresas"
            print(f"\nBuscando en {ciudad}: '{query}'...")
            try:
                results = list(ddgs.text(query, region='es-es', safesearch='off', max_results=10))
                for r in results:
                    url = r['href']
                    domain = url.split('//')[-1].split('/')[0]
                    if domain in seen_urls: continue
                    seen_urls.add(domain)
                    print(f"  Analizando: {url}")
                    details = get_company_details(url)
                    if details:
                        if details['direccion'] == "No encontrada" and (ciudad in r['body'] or "Madrid" in r['body']):
                            details['direccion'] = f"Pista: {r['body'][:120]}..."
                        companies.append(details)
                    time.sleep(1.2)
            except Exception as e: print(f"  Error en {ciudad}: {e}")

    filename = 'empresas_servidores_v4.txt'
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("EMPRESAS DE SOPORTE TÉCNICO DE SERVIDORES Y SISTEMAS (MADRID Y ALREDEDORES)\n" + "="*70 + "\n\n")
        for i, comp in enumerate(companies, 1):
            f.write(f"EMPRESA #{i}\nNombre: {comp['nombre']}\nDirección: {comp['direccion']}\nCorreo: {comp['correo']}\nWhatsApp: {comp['whatsapp']}\nRedes Sociales: {comp['redes_sociales']}\nForma de envío CV: {comp['cv_forma']}\nSitio Web: {comp['enlace']}\n" + "-" * 50 + "\n\n")
    print(f"\nFinalizado. Total empresas: {len(companies)}. Guardado en '{filename}'")

if __name__ == "__main__": main()
