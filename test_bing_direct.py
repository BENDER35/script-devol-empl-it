import requests
from bs4 import BeautifulSoup

def search_bing(query):
    url = f"https://www.bing.com/search?q={query}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            links = []
            # organic results usually in <li> with class 'b_algo'
            for li in soup.find_all('li', class_='b_algo'):
                a = li.find('a', href=True)
                if a:
                    links.append({
                        'title': a.get_text(),
                        'href': a['href'],
                        'body': li.get_text() # snippet
                    })
            return links
    except Exception as e:
        print(f"Error en Bing: {e}")
    return []

if __name__ == "__main__":
    results = search_bing("oferta empleo informatica madrid")
    print(f"Resultados Bing: {len(results)}")
    for r in results[:3]:
        print(r)
