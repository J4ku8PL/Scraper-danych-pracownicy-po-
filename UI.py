import threading
import tkinter as tk
from tkinter import ttk #biblioteki 

import time

from splash import pokaz_splash, wysrodkuj, MIN_MS              # okno z dashboardem i wykresami

# kolumny tabeli: (klucz w danych, nagłówek, szerokość w pikselach)
KOLUMNY = (
    ("tytul", "Tytuł", 130),
    ("imie", "Imię", 110),
    ("nazwisko", "Nazwisko", 200),
    ("jednostka", "Jednostka", 540),
)

THEME_BG = "#2b2b2b"
THEME_FG = "#e8e8e8"
THEME_ACCENT = "#4a9eff"
THEME_ACCENT_FG = "#ffffff"
THEME_FIELD_BG = "#3c3c3c"
THEME_FONT = ("Segoe UI", 10)
BIG_FONT = ("Segoe UI", 20, "bold")


def apply_theme(root):
    """Ustawia domyślny ciemny motyw; opcje podane przy widgecie mają pierwszeństwo."""
    root.configure(bg=THEME_BG)
    root.option_add("*background", THEME_BG)
    root.option_add("*foreground", THEME_FG)
    root.option_add("*font", THEME_FONT)
    root.option_add("*Entry.background", THEME_FIELD_BG)
    root.option_add("*Text.background", THEME_FIELD_BG)
    root.option_add("*Button.background", THEME_ACCENT)
    root.option_add("*Button.foreground", THEME_ACCENT_FG)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")   # motyw, który pozwala zmieniać kolory widgetów ttk
    except tk.TclError:
        pass
    style.configure(".", background=THEME_BG, foreground=THEME_FG,
                    fieldbackground=THEME_FIELD_BG, font=THEME_FONT)
    # niebieski pasek postępu
    style.configure("Postep.Horizontal.TProgressbar",
                    troughcolor=THEME_FIELD_BG, background=THEME_ACCENT,
                    bordercolor=THEME_BG, lightcolor=THEME_ACCENT,
                    darkcolor=THEME_ACCENT, thickness=16)
    # ciemna tabela z nagłówkami
    style.configure("Treeview", background=THEME_FIELD_BG, fieldbackground=THEME_FIELD_BG,
                    foreground=THEME_FG, rowheight=24, borderwidth=0)
    style.map("Treeview", background=[("selected", THEME_ACCENT)],
              foreground=[("selected", THEME_ACCENT_FG)])
    style.configure("Treeview.Heading", background="#444444", foreground=THEME_FG,
                    relief="flat", font=("Segoe UI", 10, "bold"))
    style.map("Treeview.Heading", background=[("active", "#555555")])
    # ciemne paski przewijania
    style.configure("TScrollbar", background="#555555", troughcolor=THEME_BG,
                    bordercolor=THEME_BG, arrowcolor=THEME_FG)


class TabelaPracownikow(tk.Frame):
    """Tabela (Treeview) z pionowym i poziomym przewijaniem."""

    def __init__(self, master):
        super().__init__(master)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(self, columns=[k[0] for k in KOLUMNY],
                                 show="headings", selectmode="browse")
        for klucz, nazwa, szer in KOLUMNY:
            self.tree.heading(klucz, text=nazwa, anchor="w")
            # tylko ostatnia kolumna (jednostka) rozciąga się z oknem
            self.tree.column(klucz, width=szer, minwidth=50, anchor="w",
                             stretch=(klucz == "jednostka"))
        pion = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        poziom = ttk.Scrollbar(self, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=pion.set, xscrollcommand=poziom.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        pion.grid(row=0, column=1, sticky="ns")
        poziom.grid(row=1, column=0, sticky="ew")

    def wypelnij(self, df):
        """Zastępuje zawartość tabeli wierszami z df."""
        self.tree.delete(*self.tree.get_children())
        klucze = [k[0] for k in KOLUMNY]
        for wartosci in df[klucze].itertuples(index=False, name=None):
            self.tree.insert("", "end", values=wartosci)
        if self.tree.get_children():
            self.tree.yview_moveto(0)
            self.tree.xview_moveto(0)


class Application:
    def __init__(self, root):
        self.root = root
        root.title("Główna")
        wysrodkuj(root, 900, 580)
        root.minsize(640, 400)
        apply_theme(root)

        
        # siatka okna: 3 równe kolumny (pod 3 przyciski), wiersz 2 (tabela) rośnie z oknem
        for kol in range(3):
            root.grid_columnconfigure(kol, weight=1, uniform="przyciski")
        root.grid_rowconfigure(0, weight=0)
        root.grid_rowconfigure(2, weight=1)

        # wiersz 0: duży niebieski wynik i data aktualizacji
        self.label2 = tk.Label(root, text="Brak danych", font=BIG_FONT,
                               fg=THEME_ACCENT, justify="center")
        self.label2.grid(row=0, column=0, columnspan=3, sticky="ew", padx=20, pady=(15, 5))

        # wiersz 1: wyszukiwarka (pokazuje się i znika razem z tabelą)
        self.rama_szukaj = tk.Frame(root)
        self.rama_szukaj.grid_columnconfigure(0, weight=1)
        self.label_wyniki = tk.Label(self.rama_szukaj, text="", anchor="w")
        self.label_wyniki.grid(row=0, column=0, sticky="w")
        tk.Label(self.rama_szukaj, text="Szukaj:").grid(row=0, column=1, padx=(10, 5))
        self.fraza = tk.StringVar()
        self.wyszukiarka = tk.Entry(self.rama_szukaj, textvariable=self.fraza, width=28,
                                    insertbackground=THEME_FG, relief="flat")
        self.wyszukiarka.grid(row=0, column=2, ipady=3)
        self._po_filtrze = None
        # filtrowanie uruchamia się przy każdej zmianie tekstu (z krótkim opóźnieniem)
        self.fraza.trace_add("write", self._filtr_opoznij)

        # wiersz 2: tabela pracowników
        self.tabela = TabelaPracownikow(root)
        
        # ukryty dodatek: gra w dinozaura, dostępna tylko podczas pobierania danych
        self.dino = DinoGame(root)
        self.gra_widoczna = False
        self._lista_przed_gra = False
        root.bind_all("<space>", self._klawisz_skok)
        root.bind_all("<Up>", self._klawisz_skok)
        root.bind_all("<Escape>", self._zamknij_gre)
        
        # wiersz 3: pasek ładowania z podpisem
        self.rama_pasek = tk.Frame(root)
        self.rama_pasek.grid(row=3, column=0, columnspan=3, sticky="ew", padx=20, pady=(10, 0))
        self.rama_pasek.grid_columnconfigure(0, weight=1)
        self.pasek = ttk.Progressbar(self.rama_pasek, style="Postep.Horizontal.TProgressbar",
                                     orient="horizontal", mode="determinate")
        self.pasek.grid(row=0, column=0, sticky="ew")
        self.label_pasek = tk.Label(self.rama_pasek, text="Gotowy", font=("Segoe UI", 9))
        self.label_pasek.grid(row=1, column=0, sticky="ew", pady=(3, 0))
        self._indet = False   # czy pasek jest w trybie animowanym (nieokreślonym)

        # wiersz 4: przyciski Odświerz | Statystyki | Lista
        self.ref = tk.Button(root, text="Odświerz", command=self.on_ref, relief="flat")
        self.ref.grid(row=4, column=0, sticky="ew", padx=(20, 8), pady=15, ipady=8)
        self.button_stat = tk.Button(root, text="Statystyki", command=self.on_stat, relief="flat")
        self.button_stat.grid(row=4, column=1, sticky="ew", padx=8, pady=15, ipady=8)
        self.button2 = tk.Button(root, text="Lista", command=self.on_button2, relief="flat")
        self.button2.grid(row=4, column=2, sticky="ew", padx=(8, 20), pady=15, ipady=8)

        self._watek = None            # wątek pobierający dane w tle
        self._blad = None             # komunikat błędu z wątku (None = brak błędu)
        self.df = None                # dane z CSV w pamięci
        self.okno_stat = None         # otwarte okno statystyk (lub None)
        self.lista_widoczna = False

        # na starcie pokaż to, co już jest w CSV (jeśli plik istnieje)
        if scraper.SCIEZKA_CSV.exists():
            self.wczytaj_csv()
            self.ustaw_liste(True)
        else:
            self.label2.config(text="Brak pliku CSV\nkliknij Odświerz")
            self.ustaw_liste(False)

    # ---------- pokazywanie / ukrywanie listy ----------
    def ustaw_liste(self, off):
        """Pokazuje lub chowa tabelę razem z wyszukiwarką."""
        self.lista_widoczna = off
        if off:
            self.rama_szukaj.grid_remove()
            self.tabela.grid_remove()
            self.root.grid_rowconfigure(0, weight=1)   # wynik wypełnia wolne miejsce
            self.button2.config(text="Lista")
             
        else:
            self.rama_szukaj.grid(row=1, column=0, columnspan=3, sticky="ew", padx=20, pady=5)
            self.tabela.grid(row=2, column=0, columnspan=3, sticky="nsew", padx=20, pady=5)
            self.root.grid_rowconfigure(0, weight=0)
            self.button2.config(text="Ukryj listę")
            self.odswiez_liste()

    def on_button2(self):
        if self.gra_widoczna:
            return
        self.ustaw_liste(not self.lista_widoczna)
    
    # ---------- ukryta gra ----------
    def _laduje_sie(self):
        return self._watek is not None and self._watek.is_alive()

    def _klawisz_skok(self, event):
        # klawisze z okna statystyk i spacja w wyszukiwarce nie uruchamiają gry
        if event.widget.winfo_toplevel() is not self.root:
            return None
        try:
            if isinstance(self.root.focus_get(), tk.Entry):
                return None
        except KeyError:
            pass
        if self.gra_widoczna:
            self.dino.skok()
            return "break"
        if event.keysym == "space" and self._laduje_sie():
            self._pokaz_gre()
            return "break"
        return None

    def _pokaz_gre(self):
        self._lista_przed_gra = self.lista_widoczna
        self.rama_szukaj.grid_remove()
        self.tabela.grid_remove()
        self.dino.grid(row=2, column=0, columnspan=3, sticky="nsew", padx=20, pady=5)
        self.root.grid_rowconfigure(0, weight=0)
        self.gra_widoczna = True
        self.root.focus_set()
        self.dino.start()

    def _zamknij_gre(self, _event=None):
        if not self.gra_widoczna:
            return
        self.dino.stop()
        self.dino.grid_remove()
        self.gra_widoczna = False
        self.ustaw_liste(self._lista_przed_gra)
    
    # ---------- statystyki ----------
    def on_stat(self):
        """Otwiera okno z dashboardem (lub wysuwa już otwarte na wierzch)."""
        if self.df is None:
            self.label_pasek.config(text="Brak danych - najpierw kliknij Odświerz")
            return
        self.okno_stat = statystyki.otworz_okno(self.root, self.df, self.okno_stat)

    # ---------- pasek postępu ----------
    def _tryb_nieokreslony(self, tekst):
        """Animowany pasek, gdy nie wiadomo, ile potrwa dany etap."""
        if not self._indet:
            self.pasek.config(mode="indeterminate")
            self.pasek.start(12)
            self._indet = True
        self.label_pasek.config(text=tekst)

    def _tryb_okreslony(self, wartosc, maks, tekst):
        """Zwykły pasek z konkretną wartością (np. 340 z 792)."""
        if self._indet:
            self.pasek.stop()
            self.pasek.config(mode="determinate")
            self._indet = False
        self.pasek.config(maximum=max(maks, 1), value=wartosc)
        self.label_pasek.config(text=tekst)

    def _aktualizuj_pasek(self):
        """Czyta stan scrapera (STAN i POSTEP z kod_projekt.py) i ustawia pasek."""
        etap = scraper.STAN["etap"]
        if etap == "profile" and scraper.STAN["total"]:
            total = scraper.STAN["total"]
            zrobione = scraper.POSTEP["ok"] + scraper.POSTEP["blad"]
            proc = int(100 * zrobione / total)
            self._tryb_okreslony(zrobione, total,
                                 f"Wczytywanie profili: {zrobione} / {total} ({proc}%)")
        elif etap == "zapis":
            self._tryb_nieokreslony("Zapisywanie pliku CSV...")
        else:
            self._tryb_nieokreslony("Pobieranie listy pracowników...")

    # ---------- odświeżanie ----------
    def on_ref(self):
        """Uruchamia pobieranie w osobnym wątku, żeby okno się nie zawieszało."""
        if self._watek and self._watek.is_alive():
            return   # pobieranie już trwa
        self.ref.config(state="disabled", text="Pobieram...")
        self._blad = None
        scraper.STAN.update(etap="lista", total=0)
        self._aktualizuj_pasek()
        self._watek = threading.Thread(target=self._pobierz, daemon=True)
        self._watek.start()
        self.root.focus_set() #dino   # żeby spacja nie "klikała" przycisku Odświerz
        self.dino.komunikat("")
        self.root.after(200, self._sprawdz)

    def _pobierz(self):
        """Działa w tle: uruchamia scraper i zapamiętuje ewentualny błąd."""
        try:
            scraper.uruchom_raz()
        except SystemExit as e:          # np. plik CSV otwarty w Excelu
            self._blad = str(e) or "Przerwano"
        except Exception as e:
            self._blad = f"{type(e).__name__}: {e}"

    def _sprawdz(self):
        """Co 200 ms sprawdza wątek: aktualizuje pasek, a po zakończeniu wczytuje CSV."""
        if self._watek.is_alive():
            self._aktualizuj_pasek()
            self.root.after(200, self._sprawdz)
            return
        self.ref.config(state="normal", text="Odświerz")

        #dino
        if self.gra_widoczna:
            self.dino.komunikat("Błąd pobierania - Esc = wróć do listy" if self._blad
                                else "Dane gotowe! Esc = wróć do listy")
        if self._blad:
            self._tryb_okreslony(0, 1, "Błąd - pobieranie nie powiodło się")
            # pierwsza linia błędu (Playwright dopisuje długi "Call log")
            pierwsza = self._blad.split("\n")[0]
            self.label_pasek.config(text=f"Błąd: {pierwsza}"[:150])
        else:
            self._tryb_okreslony(1, 1, "Gotowe - dane odświeżone")
            self.wczytaj_csv()
            if self.lista_widoczna:
                self.odswiez_liste()

    # ---------- dane i wyświetlanie ----------
    def wczytaj_csv(self):
        """Wczytuje CSV i aktualizuje wynik na górze okna."""
        try:
            df = pd.read_csv(scraper.SCIEZKA_CSV, dtype=str, keep_default_na=False)
        except Exception as e:
            self.label_pasek.config(text=f"Nie można wczytać CSV: {e}"[:150])
            return
        # starszy CSV mógł nie mieć niektórych kolumn
        for kol in ("tytul", "imie", "nazwisko", "jednostka", "plec", "data_pobrania"):
            if kol not in df.columns:
                df[kol] = ""
        self.df = df

        k = (df["plec"] == "K").sum()
        m = (df["plec"] == "M").sum()
        data = df["data_pobrania"].iloc[0] if len(df) else "?"
        self.label2.config(text=f"Osób: {len(df)}   (K: {k}, M: {m})\nAktualizacja: {data}")

        # jeśli okno statystyk jest otwarte, odśwież je nowymi danymi
        if self.okno_stat is not None and self.okno_stat.winfo_exists():
            self.okno_stat.aktualizuj(self.df)

    def _filtr_opoznij(self, *_):
        """Czeka 200 ms od ostatniego wciśniętego znaku, dopiero wtedy filtruje tabelę."""
        if self._po_filtrze:
            self.root.after_cancel(self._po_filtrze)
        self._po_filtrze = self.root.after(200, self.odswiez_liste)

    def odswiez_liste(self):
        """Wypełnia tabelę, uwzględniając frazę z wyszukiwarki."""
        self._po_filtrze = None
        if self.df is None:
            return
        df = self.df
        fraza = self.fraza.get().strip().lower()
        if fraza:
            # szukamy we wszystkich kolumnach naraz (tytuł, imię, nazwisko, jednostka)
            tekst = (df["tytul"] + " " + df["imie"] + " " + df["nazwisko"] + " "
                     + df["jednostka"]).str.lower()
            df = df[tekst.str.contains(fraza, regex=False)]

        self.tabela.wypelnij(df)
        self.label_wyniki.config(text=f"Wyniki: {len(df)} / {len(self.df)}")


if __name__ == "__main__":
    root = tk.Tk()
   
    root.withdraw()                        # główne okno ukryte na czas ładowania
    splash, start = pokaz_splash(root)     # logo pojawia się natychmiast

    # ciężkie biblioteki ładujemy dopiero teraz, gdy logo jest już widać
    import pandas as pd
    import kod_projekt as scraper
    import statystyki
    from dino import DinoGame

    app = Application(root)

    def zakoncz():
        splash.destroy()
        root.deiconify()                   # pokaż główne okno

    # logo widoczne co najmniej MIN_MS, nawet jeśli ładowanie poszło szybciej
    pozostalo = max(0, int(MIN_MS - (time.time() - start) * 1000))
    root.after(pozostalo, zakoncz)
    root.mainloop()