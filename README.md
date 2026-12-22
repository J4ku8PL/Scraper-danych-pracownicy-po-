# Pracownicy PO: pobieranie i analiza danych

![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![Platforma](https://img.shields.io/badge/platforma-Windows-lightgrey)
![Playwright](https://img.shields.io/badge/scraping-Playwright%20%2B%20BeautifulSoup-green)
![pandas](https://img.shields.io/badge/dane-pandas-informational)

Aplikacja desktopowa (Python, tkinter), która automatycznie pobiera publiczną listę pracowników Politechniki Opolskiej, zapisuje ją do pliku CSV i pokazuje w oknie z wyszukiwarką oraz dashboardem ze statystykami (płeć, tytuły naukowe, jednostki organizacyjne).

Projekt powstał na zaliczenie przedmiotu **Analiza źródeł danych** (Politechnika Opolska, Wydział Elektrotechniki, Automatyki i Informatyki, 2026). Ma charakter edukacyjny i nie jest związany z uczelnią.

## Spis treści

- [Funkcje](#funkcje)
- [Zrzuty ekranu](#zrzuty-ekranu)
- [Jak to działa](#jak-to-działa)
- [Wymagania i instalacja](#wymagania-i-instalacja)
- [Uruchomienie](#uruchomienie)
- [Dane przykładowe](#dane-przykładowe)
- [Konfiguracja](#konfiguracja)
- [Struktura repozytorium](#struktura-repozytorium)
- [Format danych](#format-danych)
- [Metodologia i ograniczenia](#metodologia-i-ograniczenia)
- [Prywatność i etyka](#prywatność-i-etyka)
- [Rozwiązywanie problemów](#rozwiązywanie-problemów)
- [Technologie](#technologie)
- [Autorzy](#autorzy)
- [Wykorzystanie narzędzi AI](#wykorzystanie-narzędzi-ai)
- [Licencja](#licencja)

## Funkcje

- **Automatyczne pobieranie** listy z wyszukiwarki "Znajdź pracownika" (strona doładowuje wyniki dynamicznie, więc używana jest przeglądarka sterowana programowo).
- **Pobranie tytułu naukowego i jednostki** z podstrony każdego pracownika (równolegle, z ograniczeniem obciążenia serwera).
- **Ustalenie płci** z końcówki imienia (przybliżenie, patrz [ograniczenia](#metodologia-i-ograniczenia)).
- **Zapis do CSV** z datą pobrania oraz **porównanie z poprzednią wersją** (kto został dodany, a kto zniknął).
- **Okno aplikacji**: tabela z wyszukiwarką na żywo, pasek postępu, praca w tle (okno się nie zawiesza), skalowanie z rozmiarem okna.
- **Dashboard**: kafelki z kluczowymi liczbami i wykresy, powiększanie wykresów dwuklikiem, zapis do PNG.
- **Zabezpieczenie danych**: jeśli większość profili wyjdzie bez jednostki (np. zmieniła się struktura strony), program nie nadpisuje poprzedniego pliku.

## Zrzuty ekranu

<!-- Dodaj zrzuty do folderu docs/ i odkomentuj poniższe linie:
![Okno główne](docs/okno.png)
![Dashboard](docs/dashboard.png)
-->

*(do uzupełnienia: okno główne i dashboard)*

## Jak to działa

```mermaid
flowchart LR
    A[po.edu.pl<br/>Znajdź pracownika] -->|Playwright + Edge| B[lista osób i linki]
    B -->|aiohttp + asyncio<br/>5 profili naraz| C[tytuł i jednostka<br/>z profilu]
    C -->|pandas| D[(plik CSV)]
    D --> E[okno: tabela<br/>i wyszukiwarka]
    D --> F[dashboard:<br/>wykresy i kafelki]
```

1. **Playwright** otwiera Microsoft Edge bez okna, wpisuje spację w wyszukiwarkę i przewija listę, aż przestaną się doczytywać kolejne karty.
2. **BeautifulSoup** wyciąga z kart imiona, nazwiska i linki do profili.
3. **aiohttp + asyncio** pobierają równolegle podstrony profili (domyślnie 5 naraz). Z każdej czytany jest tytuł (nagłówek `h2` przed nazwiskiem) i jednostka (pole po etykiecie "Jednostka:").
4. **pandas** składa dane, ustala płeć i zapisuje plik CSV.
5. **tkinter** wyświetla dane, a **matplotlib** rysuje wykresy.

## Wymagania i instalacja

- Windows 10 lub 11
- Python 3.12 lub nowszy
- Przeglądarka **Microsoft Edge** (jest w systemie; Playwright steruje zainstalowaną przeglądarką, więc `playwright install` nie jest potrzebne)
- Dostęp do internetu



Zawsze instaluj biblioteki tym interpreterem, którym uruchamiasz program (`python -m pip ...`), bo zwykłe `pip install` bywa przypisane do innej instalacji Pythona.

## Uruchomienie

```powershell
python gui.py
```

1. Kliknij **Odświerz**, aby pobrać aktualną listę (pełne pobranie trwa kilka minut, postęp widać na pasku).
2. Wpisz fragment tekstu w pole **Szukaj**, aby przefiltrować listę (tytuł, imię, nazwisko lub jednostka).
3. Kliknij **Statystyki**, aby otworzyć dashboard. Dwuklik na wykresie powiększa go, a **Zapisz wykresy** zapisuje wszystkie jako PNG.
4. Przycisk **Lista** chowa i pokazuje tabelę.

Moduł pobierania można też uruchomić samodzielnie w terminalu:

```powershell
python kod_projekt.py
```

## Dane przykładowe

Prawdziwe dane (imiona i nazwiska pracowników) nie są częścią repozytorium. Żeby od razu wypróbować okno i dashboard bez pobierania czegokolwiek, w folderze `dane_przykladowe/` znajduje się plik `pracownicy_po.csv` z **całkowicie fikcyjnymi** danymi: 160 wymyślonych osób, fikcyjne jednostki i adresy `example.com`. Nazwiska i imiona są losowymi kombinacjami, a ewentualna zbieżność z prawdziwymi osobami jest przypadkowa.

1. W `kod_projekt.py` ustaw `FOLDER` na folder `dane` obok kodu, np. `FOLDER = Path(__file__).resolve().parent / "dane"`.
2. Skopiuj plik przykładowy do tego folderu:

   ```powershell
   mkdir dane
   copy dane_przykladowe\pracownicy_po.csv dane\
   ```

3. Uruchom `python gui.py`. Tabela i statystyki pokażą dane przykładowe.

Kliknięcie **Odświerz** zastępuje plik prawdziwymi danymi ze strony uczelni (pobranymi lokalnie na Twój komputer).

## Konfiguracja

Ustawienia znajdują się na początku pliku `kod_projekt.py`:

| Ustawienie | Znaczenie |
|:-----------|:----------|
| `FOLDER` | Folder, w którym zapisywany jest plik CSV (zmień na własny). |
| `NAZWA_PLIKU` | Nazwa pliku wynikowego (rozszerzenie `.csv` jest dodawane automatycznie). |
| `USUN_STARE_CSV` | `True` usuwa też stare pliki `pracownicy_*.csv` z folderu. |
| `TEST` | `True` przetwarza tylko 20 osób (szybki test). Uwaga: zapisuje wtedy do pliku tylko 20 osób. |
| `WSPOLBIEZNOSC` | Liczba profili pobieranych jednocześnie (domyślnie 5, nie zwiększaj bez potrzeby). |
| `PROG_BLEDU` | Udział profili bez jednostki, powyżej którego plik nie jest nadpisywany. |

## Struktura repozytorium

```
.
├── gui.py               # okno główne (to uruchamiasz)
├── kod_projekt.py       # scraper: lista, profile, zapis CSV
├── statystyki.py        # dashboard: kafelki i wykresy
├── narzedzia_okna.py    # funkcje pomocnicze okien (centrowanie)
├── dane_przykladowe/    # fikcyjny plik CSV do wypróbowania programu
├── requirements.txt     # biblioteki zewnętrzne
├── .gitignore           # pliki CSV i cache nie trafiają do repozytorium
└── README.md
```

Plik CSV z prawdziwymi danymi powstaje lokalnie po pierwszym pobraniu i **nie jest częścią repozytorium** (w repozytorium jest tylko plik z fikcyjnymi danymi) (patrz [prywatność](#prywatność-i-etyka)).

## Format danych

| Kolumna | Opis |
|:--------|:-----|
| `tytul` | Tytuł lub stopień naukowy. Pusta wartość oznacza brak tytułu, `?` błąd pobierania profilu. |
| `imie` | Imię (pierwsze słowo z listy). |
| `nazwisko` | Nazwisko (również dwuczłonowe). |
| `jednostka` | Jednostka organizacyjna (katedra, instytut, dział). Kilka jednostek rozdzielonych średnikiem. |
| `link` | Adres profilu, pełni rolę unikalnego identyfikatora osoby. |
| `plec` | `K` lub `M`, ustalone z imienia. |
| `data_pobrania` | Data i godzina pobrania. |

## Metodologia i ograniczenia

- **Płeć jest szacowana z imienia.** Imię kończące się na "a" oznacza kobietę, pozostałe mężczyznę, z listą wyjątków (np. Kuba, Barnaba). Metoda zawodzi przy części imion zagranicznych, więc wyniki dotyczące płci są przybliżone.
- **Brak wydziałów.** Profile podają jednostkę organizacyjną, ale nie wydział, dlatego analiza opiera się na jednostkach.
- **Zależność od struktury strony.** Program korzysta z konkretnych elementów HTML (karty wyników, nagłówki `h1` i `h2`, pola `acfLabel` i `acfValue`). Zmiana układu strony przez uczelnię może wymagać poprawy selektorów w `wyciagnij_dane_profilu`.
- **Kompletność.** Liczba pobranych profili może się różnić od liczby deklarowanej przez wyszukiwarkę (np. 792 znalezione wobec 790 deklarowanych w czasie pierwszego pobrania).
- Osoby zatrudnione w kilku jednostkach są liczone na wykresie jednostek w każdej z nich.

Przykład: pełne pobranie z 8 października 2026 dało 792 osoby (około 51% kobiet i 49% mężczyzn wg metody opisanej wyżej).

## Prywatność i etyka

Imiona i nazwiska pracowników to dane osobowe, nawet jeśli są publicznie dostępne. W projekcie obowiązują zasady:

- zbierane są tylko dane potrzebne do analizy (imię, nazwisko, tytuł, jednostka), **bez adresów e-mail i numerów telefonów**,
- **plik CSV z prawdziwymi danymi nie jest publikowany w repozytorium** (jest wykluczony w `.gitignore`, a w repozytorium znajduje się wyłącznie plik z fikcyjnymi danymi przykładowymi),
- wyniki należy prezentować zbiorczo, bez wskazywania pojedynczych osób,
- odświeżaj dane rzadko: pełne pobranie to ponad 780 zapytań do serwera uczelni, a liczbę równoległych zapytań ograniczono do 5,
- przed użyciem programu sprawdź regulamin serwisu i obowiązujące przepisy (m.in. RODO).

Autorzy nie ponoszą odpowiedzialności za sposób wykorzystania programu.

## Rozwiązywanie problemów

| Problem | Rozwiązanie |
|:--------|:------------|
| `ModuleNotFoundError` | Zainstaluj brakującą bibliotekę: `python -m pip install -r requirements.txt`. |
| `Page.goto: Timeout ...` | Strona uczelni długo się ładuje. Sprawdź, czy otwiera się w przeglądarce, i spróbuj ponownie. |
| Brak okna Edge lub błąd uruchomienia przeglądarki | Upewnij się, że Microsoft Edge jest zainstalowany. |
| Kolumny tytułu i jednostki puste | Mogła się zmienić struktura profilu. Program ostrzeże i nie nadpisze poprzedniego pliku. Sprawdź kod strony narzędziami deweloperskimi (F12). |
| Błąd przy usuwaniu lub zapisie pliku CSV | Plik jest otwarty w Excelu. Zamknij go i spróbuj ponownie. |

## Technologie

| Biblioteka | Zastosowanie |
|:-----------|:-------------|
| playwright | sterowanie przeglądarką Edge, pobranie dynamicznej listy |
| beautifulsoup4 | analiza kodu HTML |
| aiohttp, asyncio | równoległe pobieranie profili |
| pandas | tabele, zapis i odczyt CSV |
| matplotlib | wykresy |
| tkinter, threading | okno aplikacji i praca w tle |

## Autorzy

Jakub Kulig, Miłosz Kapek, Kacper Łapajski

Prowadząca: dr inż. Alina Kaleta-Jurowska

## Wykorzystanie narzędzi AI

Przy tworzeniu kodu i dokumentacji korzystano z narzędzi AI (Claude, Gemini). Analiza struktury strony, testowanie, weryfikacja wyników i decyzje projektowe zostały wykonane przez zespół.

## Licencja

*(do uzupełnienia, np. MIT. Wybór licencji: https://choosealicense.com)*
