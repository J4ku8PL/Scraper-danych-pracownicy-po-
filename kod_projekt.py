import asyncio
import re
import time
from datetime import datetime
from pathlib import Path

import aiohttp
import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

# ====== USTAWIENIA ======
FOLDER = Path(r"g:\studia\2rok\Analiza źródeł\Kod")   # Ścieżka do folderu
NAZWA_PLIKU = "pracownicy_po"   # nazwa pliku
USUN_STARE_CSV = True           # True = usuwa stare pliki "pracownicy_*.csv" z tego folderu
TEST = False                    # True = tylko 20 osób (szybki test)
TEST_N = 20
WSPOLBIEZNOSC = 5               # ile zapytań naraz do serwera uczelni
PROG_BLEDU = 0.5                # powyżej tej części profili bez jednostki nie nadpisujemy pliku
# ========================

URL_GLOWNA = "https://po.edu.pl/strona-glowna/znajdz-pracownika/"
FOLDER.mkdir(parents=True, exist_ok=True)

if not NAZWA_PLIKU.lower().endswith(".csv"):
    NAZWA_PLIKU += ".csv"
SCIEZKA_CSV = FOLDER / NAZWA_PLIKU

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

MESKIE_Z_A = {"Kuba", "Barnaba", "Kosma", "Luca", "Bonawentura"}
ZENSKIE_BEZ_A = {"Ritu", "Beatrycze", "Noemi"}

POSTEP = {"ok": 0, "blad": 0, "start": time.time()}
STAN = {"etap": "", "total": 0}   # dla paska postępu w oknie


def rozpoznaj_plec(imie: str) -> str:
    imie = imie.strip().capitalize()
    if imie in MESKIE_Z_A:
        return "M"
    if imie in ZENSKIE_BEZ_A:
        return "K"
    return "K" if imie.endswith("a") else "M"


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def pobierz_linki_glowne(page) -> list[dict]:
    print("\n[1/2] Pobieranie listy z wyszukiwarki PO...")
    page.set_default_timeout(60000)
    page.goto(URL_GLOWNA, wait_until="domcontentloaded")
    try:
        page.wait_for_selector("input[name='searchword']", timeout=30000)
    except Exception:
        pass   # jeśli pola nie ma, dalej sprawdzimy, czy są wyniki

    pole = page.locator("input[name='searchword']")
    if pole.count() > 0:
        pole.first.fill(" ")
        pole.first.press("Enter")
        page.wait_for_timeout(2000)

    ostatnia, puste = 0, 0
    for _ in range(60):
        liczba = page.locator("div.card-body a").count()
        if liczba == ostatnia and liczba > 0:
            puste += 1
            if puste >= 4:
                break
        else:
            puste = 0
        ostatnia = liczba
        page.mouse.wheel(0, 100000)
        page.wait_for_timeout(800)

    soup = BeautifulSoup(page.content(), "html.parser")
    osoby = {}
    for a in soup.select("div.card-body a"):
        link = a.get("href", "")
        if "/pracownicy/" in link:
            if not link.startswith("http"):
                link = "https://po.edu.pl" + link
            osoby[link] = {"link": link, "raw": norm(a.get_text(" ", strip=True))}

    print(f"Znaleziono profili: {len(osoby)}")
    return list(osoby.values())


def wyciagnij_dane_profilu(html: str) -> tuple[str, str]:
    """Zwraca (tytul, jednostka) z podstrony profilu.
    Tytuł: pierwszy niepusty <h2> przed <h2> z imieniem i nazwiskiem (takim jak <h1>).
    Jednostka: wartość (div.acfValue) po etykiecie 'Jednostka:' (div.acfLabel)."""
    soup = BeautifulSoup(html, "html.parser")

    h1 = soup.find("h1")
    imie_nazwisko = norm(h1.get_text(" ", strip=True)) if h1 else ""

    tytul = ""
    for h2 in soup.find_all("h2"):
        tekst = norm(h2.get_text(" ", strip=True))
        if not tekst:
            continue
        if tekst == imie_nazwisko:
            break          # doszliśmy do nazwiska, a przed nim nie było tytułu
        tytul = tekst
        break

    jednostki = []
    for etykieta in soup.select("div.acfLabel"):
        if norm(etykieta.get_text(" ", strip=True)).lower().startswith("jednostka"):
            wartosc = etykieta.find_next_sibling(
                lambda tag: tag.name == "div" and "acfValue" in (tag.get("class") or [])
            )
            if wartosc:
                t = norm(wartosc.get_text(" ", strip=True))
                if t and t not in jednostki:
                    jednostki.append(t)

    return tytul, "; ".join(jednostki)


async def pobierz_profil(session, osoba, semaphore):
    imie_nazwisko = osoba["raw"].replace(" – ", "-").split()
    wynik = {
        "tytul": "?",
        "jednostka": "?",
        "imie": imie_nazwisko[0] if imie_nazwisko else "",
        "nazwisko": " ".join(imie_nazwisko[1:]),
        "link": osoba["link"],
    }
    async with semaphore:
        try:
            async with session.get(
                osoba["link"], headers=HEADERS,
                timeout=aiohttp.ClientTimeout(total=20),
            ) as r:
                if r.status != 200:
                    raise RuntimeError(f"status {r.status}")
                html = await r.text()
            wynik["tytul"], wynik["jednostka"] = wyciagnij_dane_profilu(html)
            POSTEP["ok"] += 1
        except Exception as e:
            POSTEP["blad"] += 1
            if POSTEP["blad"] <= 5:
                print(f"BŁĄD {osoba['link']}: {type(e).__name__} {e}")
        zrobione = POSTEP["ok"] + POSTEP["blad"]
        if zrobione % 25 == 0:
            print(f"  {zrobione} przetworzonych (błędy: {POSTEP['blad']}), "
                  f"{time.time() - POSTEP['start']:.0f} s")
    return wynik


async def pobierz_wszystkie(lista):
    print(f"\n[2/2] Pobieranie tytułów i jednostek z {len(lista)} profili...")
    sem = asyncio.Semaphore(WSPOLBIEZNOSC)
    async with aiohttp.ClientSession() as session:
        return await asyncio.gather(*[pobierz_profil(session, o, sem) for o in lista])


def usun_stare_pliki():
    """Kasuje poprzedni plik o wybranej nazwie oraz (opcjonalnie) inne
    pliki 'pracownicy_*.csv' w wybranym folderze. Inne CSV nie są ruszane."""
    do_usuniecia = set()
    if SCIEZKA_CSV.exists():
        do_usuniecia.add(SCIEZKA_CSV)
    if USUN_STARE_CSV:
        do_usuniecia.update(FOLDER.glob("pracownicy_*.csv"))

    for plik in sorted(do_usuniecia):
        try:
            plik.unlink()
            print("Usunięto:", plik.name)
        except PermissionError:
            raise SystemExit(f"Nie można usunąć {plik.name} - zamknij go w Excelu i uruchom ponownie.")


def sprawdz_jakosc(df):
    """Zabezpieczenie: gdy większość profili wyszła bez jednostki, nie nadpisujemy danych."""
    bez = df["jednostka"].isin(["", "?"]).mean()
    print(f"\nProfile bez jednostki: {bez:.0%} (limit {PROG_BLEDU:.0%})")
    if bez > PROG_BLEDU:
        raise SystemExit(
            f"Ponad {PROG_BLEDU:.0%} profili bez jednostki - pliku nie nadpisano. "
            "Sprawdź strukturę profilu (diagnoza2.py) lub połączenie.")


def uruchom_raz():
    STAN.update(etap="lista", total=0)
    with sync_playwright() as p:
        przegladarka = p.chromium.launch(channel="msedge", headless=True)
        strona = przegladarka.new_page()
        lista = pobierz_linki_glowne(strona)
        przegladarka.close()

    if not lista:
        print("Brak linków do przetworzenia. Nic nie usunięto.")
        return
    if TEST:
        lista = lista[:TEST_N]
        print(f"TRYB TESTOWY: tylko {len(lista)} osób")

    STAN.update(etap="profile", total=len(lista))
    POSTEP.update(ok=0, blad=0, start=time.time())
    wyniki = asyncio.run(pobierz_wszystkie(lista))

    df = pd.DataFrame(wyniki)
    df = df[["tytul", "imie", "nazwisko", "jednostka", "link"]]
    df["plec"] = df["imie"].apply(rozpoznaj_plec)
    df["data_pobrania"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sprawdz_jakosc(df)   # przy złych danych kończy działanie PRZED usunięciem starego pliku

    # porównanie z poprzednią wersją - PRZED jej usunięciem
    if not TEST and SCIEZKA_CSV.exists():
        poprz = pd.read_csv(SCIEZKA_CSV)
        if "link" in poprz.columns:
            nowi = df[~df["link"].isin(poprz["link"])]
            znikli = poprz[~poprz["link"].isin(df["link"])]
            print(f"\nZmiany od ostatniego razu: +{len(nowi)} / -{len(znikli)}")
            if len(nowi):
                print("Nowi:", ", ".join(nowi["imie"] + " " + nowi["nazwisko"]))
            if len(znikli):
                print("Usunięci:", ", ".join(znikli["imie"] + " " + znikli["nazwisko"]))

    # kasowanie dopiero po udanym pobraniu
    STAN.update(etap="zapis")
    print()
    usun_stare_pliki()

    df.to_csv(SCIEZKA_CSV, index=False, encoding="utf-8-sig")

    print(f"\nZapisano {len(df)} osób: {SCIEZKA_CSV}")
    print("\nPłeć:\n" + df["plec"].value_counts().to_string())
    print("\nBłędy pobierania profili (oznaczone '?'):", (df["tytul"] == "?").sum())
    print("Bez tytułu (puste):", (df["tytul"] == "").sum())
    print("Bez jednostki (puste):", (df["jednostka"] == "").sum())
    print("\nNajczęstsze tytuły:")
    print(df["tytul"].value_counts().head(10).to_string())
    print("\nNajliczniejsze jednostki:")
    print(df["jednostka"].value_counts().head(10).to_string())


def glowna_petla():
    while True:
        try:
            uruchom_raz()
        except (Exception, SystemExit) as e:
            print(f"Błąd: {type(e).__name__}: {e}")
        k = input("\n[ENTER] = pobierz ponownie | [Q + ENTER] = wyjdź: ")
        if k.strip().lower() == "q":
            break


if __name__ == "__main__":
    glowna_petla()