import math
import time
import tkinter as tk
from pathlib import Path

LOGO = Path(__file__).parent / "logo.png"   # Twój plik z logo (PNG), leży obok gui.py
TLO = "#2b2b2b"
MIN_MS = 1500            # minimalny czas pokazywania logo (ms)
SZEROKOSC_LOGA = 1453     # docelowa szerokość logo w pikselach (zwiększ, żeby okno było większe)
MARGINES = 60            # odstęp logo od krawędzi okna w pikselach

def wysrodkuj(okno, szer, wys):
    """Ustawia okno o podanym rozmiarze dokładnie na środku ekranu
    (rozmiar jest ograniczany, żeby okno nie wychodziło poza ekran)."""
    sw, sh = okno.winfo_screenwidth(), okno.winfo_screenheight()
    szer, wys = min(szer, sw - 40), min(wys, sh - 80)
    x = (sw - szer) // 2
    y = (sh - wys) // 2
    okno.geometry(f"{szer}x{wys}+{x}+{y}")

def _dopasuj(obraz, docelowa):
    """Skaluje obraz do zbliżonej szerokości (Tkinter potrafi tylko całkowite krotności)."""
    if obraz.width() >= docelowa:
        # zmniejszanie: co n-ty piksel
        return obraz.subsample(math.ceil(obraz.width() / docelowa))
    # powiększanie: każdy piksel n razy
    return obraz.zoom(max(1, round(docelowa / obraz.width())))


def pokaz_splash(root, plik=LOGO):
    """Pokazuje okienko startowe z logo na środku ekranu. Zwraca (okno, czas startu)."""
    okno = tk.Toplevel(root)
    okno.withdraw()               # ukryte, dopóki nie policzymy rozmiaru i pozycji
    okno.overrideredirect(True)   # bez paska tytułu i ramki
    okno.configure(bg=TLO)
    try:
        obraz = _dopasuj(tk.PhotoImage(file=str(plik)), SZEROKOSC_LOGA)
        etykieta = tk.Label(okno, image=obraz, bg=TLO, bd=0)
        etykieta.image = obraz   # trzeba trzymać referencję, inaczej obraz zniknie
        etykieta.pack(padx=MARGINES, pady=(MARGINES, 20))
    except tk.TclError:
        # brak pliku lub zły format: pokaż napis zamiast logo
        tk.Label(okno, text="Pracownicy PO", font=("Segoe UI", 32, "bold"),
                 fg="#4a9eff", bg=TLO).pack(padx=MARGINES + 40, pady=(MARGINES, 20))
    tk.Label(okno, text="Ładowanie...", font=("Segoe UI", 12),
             fg="#a0a0a0", bg=TLO).pack(pady=(0, MARGINES // 2))

    # rozmiar okna po ułożeniu wszystkich elementów
    okno.update_idletasks()
    w, h = okno.winfo_reqwidth(), okno.winfo_reqheight()
    x = (okno.winfo_screenwidth() - w) // 2
    y = (okno.winfo_screenheight() - h) // 2
    pozycja = f"{w}x{h}+{x}+{y}"

    okno.geometry(pozycja)
    okno.attributes("-topmost", True)
    okno.deiconify()      # dopiero teraz pokazujemy okno
    okno.update()         # wymusza narysowanie przed dalszym ładowaniem
    okno.geometry(pozycja)   # ponownie po pokazaniu, na wypadek gdyby system przesunął okno
    okno.update()
    return okno, time.time()