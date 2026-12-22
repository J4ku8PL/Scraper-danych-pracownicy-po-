import re
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

LINK = "https://po.edu.pl/pracownicy/szczepan-paszkiel/"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                         "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}


def raport(nazwa, html):
    soup = BeautifulSoup(html, "html.parser")
    print("=" * 70)
    print(nazwa, "| długość:", len(html))
    print("title:", soup.title.get_text(strip=True) if soup.title else None)
    for h in soup.find_all(["h1", "h2"]):
        print(f"  <{h.name} class={h.get('class')}>", h.get_text(" ", strip=True)[:80])
    print("acfLabel:", len(soup.select("div.acfLabel")), "| acfValue:", len(soup.select("div.acfValue")))
    for el in soup.find_all(string=re.compile("Jednostka", re.I))[:3]:
        print("  tekst 'Jednostka' w:", el.parent.name, el.parent.get("class"))
    print("początek treści:", re.sub(r"\s+", " ", soup.get_text(" ", strip=True))[:250])


r = requests.get(LINK, headers=HEADERS, timeout=30)
print("requests status:", r.status_code)
raport("REQUESTS", r.text)
open("profil_requests.html", "w", encoding="utf-8").write(r.text)

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    page = b.new_page()
    page.goto(LINK, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(3000)
    html = page.content()
    b.close()
raport("EDGE", html)
open("profil_edge.html", "w", encoding="utf-8").write(html)