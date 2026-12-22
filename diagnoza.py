import re
import requests
from bs4 import BeautifulSoup

LINKI = [
    "https://po.edu.pl/pracownicy/anna-jandziak/",
    "https://po.edu.pl/pracownicy/szczepan-paszkiel/",
    "https://po.edu.pl/pracownicy/tadeusz-lagoda/",
]
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
SLOWA = re.compile(r"\b(dr|prof|mgr|inż|hab|wydział|katedra|instytut|zakład|jednostka)\b", re.I)

for i, link in enumerate(LINKI, 1):
    r = requests.get(link, headers=HEADERS, timeout=20)
    print("=" * 70)
    print(link, "| status:", r.status_code, "| dlugosc:", len(r.text))
    plik = f"profil_{i}.html"
    with open(plik, "w", encoding="utf-8") as f:
        f.write(r.text)
    soup = BeautifulSoup(r.text, "html.parser")
    print("title:", soup.title.get_text(strip=True) if soup.title else None)
    for h in soup.find_all(["h1", "h2", "h3"]):
        print(f"  <{h.name} class={h.get('class')}>", h.get_text(" ", strip=True)[:100])
    print("--- elementy ze słowami kluczowymi ---")
    for el in soup.find_all(["p", "li", "span", "div", "dd", "dt", "td"]):
        if el.find(["p", "li", "div", "td"]):
            continue
        t = el.get_text(" ", strip=True)
        if t and len(t) < 150 and SLOWA.search(t):
            print(f"  <{el.name} class={el.get('class')}>", t)