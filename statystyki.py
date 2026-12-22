import math
import re
import tkinter as tk
from tkinter import filedialog, messagebox

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure
from splash import wysrodkuj

BG = "#2b2b2b"
CARD = "#353535"
FG = "#e8e8e8"
MUTED = "#a0a0a0"
FIELD = "#3c3c3c"
ACCENT = "#4a9eff"
KOLOR_K = "#ff7eb6"
KOLOR_M = "#4a9eff"
LIST_FONT = ("Consolas", 10)
TITLE_FONT = ("Segoe UI", 20, "bold")
KPI_FONT = ("Segoe UI", 26, "bold")
KOLUMNY_DASHBOARDU = 2   # siatka wykresów: 2 kolumny
TOP_JEDNOSTEK = 12       # ile największych jednostek pokazać na wykresie

# kolejność kategorii tytułów od najwyższego
KOLEJNOSC = ["prof.", "dr hab., prof. PO", "dr hab.", "dr", "mgr",
             "lic./inż./inne", "brak tytułu"]
DR_PLUS = ["prof.", "dr hab., prof. PO", "dr hab.", "dr"]


# ======================= PRZYGOTOWANIE DANYCH =======================
def kategoria_tytulu(t: str):
    """Sprowadza zapis tytułu do jednej z kategorii (None = błąd pobierania)."""
    t = str(t).strip().lower()
    if t == "?":
        return None
    if not t:
        return "brak tytułu"
    if "prof" in t:
        return "dr hab., prof. PO" if re.search(r"\bpo\b|uczelni", t) else "prof."
    if "hab" in t:
        return "dr hab."
    if re.search(r"\bdr\b", t):
        return "dr"
    if "mgr" in t:
        return "mgr"
    return "lic./inż./inne"


def przygotuj(df: pd.DataFrame) -> pd.DataFrame:
    """Dodaje kolumnę tytul_kat. Wywoływane raz, wynik trafia do kafelków i wykresów."""
    df = df.copy()
    for kol in ("tytul", "jednostka", "plec"):
        if kol not in df.columns:
            df[kol] = ""
    df["tytul_kat"] = df["tytul"].map(kategoria_tytulu)
    return df


def _proc(a, b):
    return 100 * a / b if b else 0.0


def _jednostki(df: pd.DataFrame) -> pd.Series:
    """Jedna jednostka na wiersz (osoby z kilkoma jednostkami rozdzielone po ';')."""
    j = df["jednostka"].str.split(";").explode().str.strip()
    return j[j != ""]


# ======================= KAFELKI I TABELE =======================
def kafelki(df: pd.DataFrame):
    """Lista (nazwa, wartość, podpis, kolor) dla kafelków na górze dashboardu."""
    n = len(df)
    k = int((df["plec"] == "K").sum())
    m = int((df["plec"] == "M").sum())
    dr = df[df["tytul_kat"].isin(DR_PLUS)]
    kd = int((dr["plec"] == "K").sum())
    return [
        ("Pracownicy", f"{n}", "wszystkie osoby z listy", ACCENT),
        ("Kobiety", f"{_proc(k, n):.1f}%", f"{k} osób", KOLOR_K),
        ("Mężczyźni", f"{_proc(m, n):.1f}%", f"{m} osób", KOLOR_M),
        ("Kadra z dr i wyżej", f"{len(dr)}", f"w tym kobiet: {_proc(kd, len(dr)):.1f}%", ACCENT),
        ("Jednostki", f"{_jednostki(df).nunique()}", "różnych katedr, instytutów i działów", ACCENT),
    ]


def _tabela_plec(df, kolumna, kolejnosc=None):
    """Tabela: liczba K, M, razem i udział kobiet w % dla każdej wartości kolumny."""
    tab = pd.crosstab(df[kolumna], df["plec"])
    tab = tab.reindex(index=kolejnosc if kolejnosc else tab.index,
                      columns=["K", "M"], fill_value=0)
    tab["razem"] = tab["K"] + tab["M"]
    tab["% K"] = (100 * tab["K"] / tab["razem"].where(tab["razem"] > 0)).round(1)
    return tab[tab["razem"] > 0]


def analizuj(df: pd.DataFrame) -> str:
    """Tekst do okna 'Tabele'. df jest po przygotuj()."""
    n = len(df)
    if n == 0:
        return "Brak danych do analizy."
    k = int((df["plec"] == "K").sum())
    m = int((df["plec"] == "M").sum())
    d_t = df[df["tytul_kat"].notna()]
    return "\n".join([
        f"Liczba osób: {n}",
        f"Kobiety:     {k} ({_proc(k, n):.1f}%)",
        f"Mężczyźni:   {m} ({_proc(m, n):.1f}%)",
        "",
        "Według tytułu:",
        _tabela_plec(d_t, "tytul_kat", KOLEJNOSC).to_string(),
        "",
        f"Błędy pobierania tytułu: {int(df['tytul_kat'].isna().sum())}",
        "Uwaga: płeć ustalona z końcówki imienia (przybliżenie).",
    ])


# ======================= WYKRESY =======================
# Funkcja rysuje na osi ax i zwraca False, gdy nie ma czego rysować.

def wykres_plec(df, ax):
    s = (df["plec"].value_counts().reindex(["K", "M"], fill_value=0)
         .rename({"K": "Kobiety", "M": "Mężczyźni"}))
    s = s[s > 0]
    if s.empty:
        return False
    kolory = {"Kobiety": KOLOR_K, "Mężczyźni": KOLOR_M}
    s.plot.pie(ax=ax, colors=[kolory[i] for i in s.index],
               autopct="%1.1f%%", startangle=90)
    ax.set_ylabel("")


def wykres_jednostki(df, ax):
    j = _jednostki(df)
    if j.empty:
        return False
    s = j.value_counts().head(TOP_JEDNOSTEK).sort_values()
    # długie nazwy skracamy, żeby nie zjadły miejsca wykresowi
    s.index = [i if len(i) <= 42 else i[:39] + "..." for i in s.index]
    s.plot.barh(ax=ax, color=ACCENT)
    ax.set_xlabel("liczba osób")
    ax.set_ylabel("")


def wykres_tytuly(df, ax):
    s = df["tytul_kat"].value_counts().reindex(KOLEJNOSC[::-1], fill_value=0)
    s = s[s > 0]
    if s.empty:
        return False
    s.plot.barh(ax=ax, color=ACCENT)
    ax.set_xlabel("liczba osób")
    ax.set_ylabel("")


def wykres_plec_tytul(df, ax):
    d = df[df["tytul_kat"].notna()]
    if d.empty:
        return False
    tab = _tabela_plec(d, "tytul_kat", KOLEJNOSC[::-1])
    proc = tab[["K", "M"]].div(tab["razem"], axis=0) * 100
    proc.index = [f"{t} ({n})" for t, n in zip(tab.index, tab["razem"])]
    proc.plot.barh(ax=ax, stacked=True, color=[KOLOR_K, KOLOR_M])
    ax.set_xlim(0, 100)
    ax.set_xlabel("% osób")
    ax.set_ylabel("")


# (nazwa, tytuł wykresu, funkcja rysująca). Aby dodać wykres, dopisz wiersz
# i napisz funkcję jak wyżej. Dashboard sam dołoży kolejny wiersz siatki.
WYKRESY = [
    ("Płeć", "Podział według płci", wykres_plec),
    ("Jednostki", f"{TOP_JEDNOSTEK} największych jednostek", wykres_jednostki),
    ("Tytuły", "Tytuły naukowe", wykres_tytuly),
    ("Płeć wg tytułu", "Płeć według tytułu (%)", wykres_plec_tytul),
]


def _styluj(fig, ax, tytul, baza):
    fig.patch.set_facecolor(BG)
    ax.set_facecolor(FIELD)
    ax.set_title(tytul, color=FG, fontsize=baza + 2, fontweight="bold")
    ax.tick_params(colors=FG, labelsize=baza)
    for os_ in (ax.xaxis, ax.yaxis):
        os_.label.set_color(FG)
        os_.label.set_fontsize(baza)
    for s in ax.spines.values():
        s.set_color(MUTED)
    for t in ax.texts:
        t.set_color(FG)
        t.set_fontsize(baza)
    leg = ax.get_legend()
    if leg:
        leg.get_frame().set_facecolor(FIELD)
        leg.get_frame().set_edgecolor(MUTED)
        if leg.get_title():
            leg.get_title().set_color(FG)
            leg.get_title().set_fontsize(baza - 1)
        for t in leg.get_texts():
            t.set_color(FG)
            t.set_fontsize(baza - 1)


def zbuduj_wykres(df, tytul, funkcja, rozmiar=(4, 3), baza=8):
    """Tworzy Figure z jednego wykresu; błąd lub brak danych daje czytelny komunikat."""
    fig = Figure(figsize=rozmiar, dpi=100, layout="constrained")
    ax = fig.add_subplot(111)
    komunikat = None
    try:
        if funkcja(df, ax) is False:
            komunikat = "Brak danych do wykresu"
    except Exception as e:
        komunikat = f"Błąd wykresu:\n{type(e).__name__}: {e}"
    if komunikat:
        ax.clear()
        ax.set_axis_off()
        ax.set_title(tytul, color=FG, fontsize=baza + 2, fontweight="bold")
        ax.text(0.5, 0.5, komunikat, ha="center", va="center", color=MUTED,
                fontsize=baza + 1, transform=ax.transAxes, wrap=True)
        fig.patch.set_facecolor(BG)
    else:
        _styluj(fig, ax, tytul, baza)
    return fig


# ======================= DASHBOARD =======================
class OknoStatystyk(tk.Toplevel):
    def __init__(self, master, df: pd.DataFrame):
        super().__init__(master)
        self.title("Statystyki - dashboard")
        wysrodkuj(self, 1200, 760)
        self.minsize(900, 600)
        self.configure(bg=BG)
        self._dane = None
        self._canvasy = []
        self._karty = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # nagłówek
        naglowek = tk.Frame(self)
        naglowek.grid(row=0, column=0, sticky="ew", padx=20, pady=(15, 5))
        naglowek.grid_columnconfigure(0, weight=1)
        tk.Label(naglowek, text="Pracownicy Politechniki Opolskiej", font=TITLE_FONT,
                 fg=ACCENT, anchor="w").grid(row=0, column=0, sticky="w")
        self.data_label = tk.Label(naglowek, text="", fg=MUTED, anchor="e")
        self.data_label.grid(row=0, column=1, sticky="e")
        tk.Button(naglowek, text="Tabele", command=self._pokaz_tabele, relief="flat"
                  ).grid(row=0, column=2, padx=(15, 5), ipadx=10, ipady=2)
        tk.Button(naglowek, text="Zapisz wykresy", command=self._zapisz, relief="flat"
                  ).grid(row=0, column=3, padx=(5, 0), ipadx=10, ipady=2)

        # kafelki (tworzone raz, potem tylko aktualizowane)
        rama_kafli = tk.Frame(self)
        rama_kafli.grid(row=1, column=0, sticky="ew", padx=20, pady=10)
        for i in range(5):
            rama_kafli.grid_columnconfigure(i, weight=1, uniform="kafle")
            karta = tk.Frame(rama_kafli, bg=CARD)
            karta.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 6, 0 if i == 4 else 6))
            nazwa = tk.Label(karta, bg=CARD, fg=MUTED, anchor="w", font=("Segoe UI", 10))
            nazwa.pack(fill="x", padx=14, pady=(10, 0))
            wartosc = tk.Label(karta, bg=CARD, anchor="w", font=KPI_FONT)
            wartosc.pack(fill="x", padx=14)
            podpis = tk.Label(karta, bg=CARD, fg=MUTED, anchor="w", font=("Segoe UI", 9))
            podpis.pack(fill="x", padx=14, pady=(0, 10))
            self._karty.append((nazwa, wartosc, podpis))

        # siatka wykresów
        self.siatka = tk.Frame(self)
        self.siatka.grid(row=2, column=0, sticky="nsew", padx=20, pady=(0, 5))
        wiersze = math.ceil(len(WYKRESY) / KOLUMNY_DASHBOARDU)
        for c in range(KOLUMNY_DASHBOARDU):
            self.siatka.grid_columnconfigure(c, weight=1, uniform="wykresy")
        for r in range(wiersze):
            self.siatka.grid_rowconfigure(r, weight=1, uniform="wykresy")
        self.komorki = []
        for i in range(len(WYKRESY)):
            komorka = tk.Frame(self.siatka, bg=BG, highlightthickness=1,
                               highlightbackground=CARD)
            komorka.grid(row=i // KOLUMNY_DASHBOARDU, column=i % KOLUMNY_DASHBOARDU,
                         sticky="nsew", padx=3, pady=3)
            self.komorki.append(komorka)

        # stopka
        self.stopka = tk.Label(self, text="", fg=MUTED, anchor="w", font=("Segoe UI", 9))
        self.stopka.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 10))

        self.aktualizuj(df)

    def aktualizuj(self, df: pd.DataFrame):
        """Przelicza cały dashboard (wywoływane też po odświeżeniu danych)."""
        try:
            dane = przygotuj(df)
        except Exception as e:
            self.stopka.config(text=f"Błąd przygotowania danych: {type(e).__name__}: {e}")
            return
        self._dane = dane

        data = df["data_pobrania"].iloc[0] if len(df) and "data_pobrania" in df else "?"
        self.data_label.config(text=f"Dane z: {data}")

        for (nazwa, wartosc, podpis), (n, w, p, kolor) in zip(self._karty, kafelki(dane)):
            nazwa.config(text=n)
            wartosc.config(text=w, fg=kolor)
            podpis.config(text=p)

        self._canvasy.clear()
        for i, (komorka, (nazwa, tytul, funkcja)) in enumerate(zip(self.komorki, WYKRESY)):
            for w in komorka.winfo_children():
                w.destroy()
            fig = zbuduj_wykres(dane, tytul, funkcja)
            canvas = FigureCanvasTkAgg(fig, master=komorka)
            widget = canvas.get_tk_widget()
            widget.pack(fill="both", expand=True)
            widget.bind("<Double-Button-1>", lambda _e, idx=i: self._powieksz(idx))
            canvas.draw_idle()
            self._canvasy.append(canvas)

        self.stopka.config(text=(
            "Płeć ustalona z końcówki imienia (przybliżenie)  •  "
            f"błędy pobierania tytułu: {int(dane['tytul_kat'].isna().sum())}  •  "
            "dwuklik na wykresie = powiększenie"))

    # ---------- dodatkowe okna ----------
    def _powieksz(self, idx):
        if self._dane is None:
            return
        nazwa, tytul, funkcja = WYKRESY[idx]
        okno = tk.Toplevel(self)
        okno.title(nazwa)
        okno.geometry("900x650")
        okno.configure(bg=BG)
        okno.grid_columnconfigure(0, weight=1)
        okno.grid_rowconfigure(0, weight=1)
        fig = zbuduj_wykres(self._dane, tytul, funkcja, rozmiar=(9, 6), baza=10)
        canvas = FigureCanvasTkAgg(fig, master=okno)
        canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        pasek = NavigationToolbar2Tk(canvas, okno, pack_toolbar=False)
        pasek.grid(row=1, column=0, sticky="ew")
        canvas.draw_idle()

    def _pokaz_tabele(self):
        if self._dane is None:
            return
        okno = tk.Toplevel(self)
        okno.title("Tabele")
        okno.geometry("720x560")
        okno.configure(bg=BG)
        okno.grid_columnconfigure(0, weight=1)
        okno.grid_rowconfigure(0, weight=1)
        pole = tk.Text(okno, font=LIST_FONT, wrap="none", relief="flat", padx=10, pady=10)
        pole.grid(row=0, column=0, sticky="nsew")
        pion = tk.Scrollbar(okno, command=pole.yview)
        pion.grid(row=0, column=1, sticky="ns")
        pole.configure(yscrollcommand=pion.set)
        try:
            pole.insert("1.0", analizuj(self._dane))
        except Exception as e:
            pole.insert("1.0", f"Błąd analizy: {type(e).__name__}: {e}")
        pole.config(state="disabled")

    def _zapisz(self):
        """Zapisuje wszystkie wykresy jako PNG (większe, 150 dpi) do wybranego folderu."""
        if self._dane is None:
            return
        folder = filedialog.askdirectory(parent=self, title="Folder na wykresy")
        if not folder:
            return
        try:
            for i, (nazwa, tytul, funkcja) in enumerate(WYKRESY, 1):
                fig = zbuduj_wykres(self._dane, tytul, funkcja, rozmiar=(9, 6), baza=10)
                sciezka = f"{folder}/{i:02d}_{nazwa.replace(' ', '_')}.png"
                fig.savefig(sciezka, dpi=150, facecolor=fig.get_facecolor())
        except Exception as e:
            messagebox.showerror("Błąd zapisu", f"{type(e).__name__}: {e}", parent=self)
            return
        messagebox.showinfo("Zapisano", f"Zapisano {len(WYKRESY)} wykresów w:\n{folder}",
                            parent=self)


def otworz_okno(master, df: pd.DataFrame, istniejace=None):
    """Zwraca okno statystyk: jeśli już otwarte, tylko je odświeża i wysuwa na wierzch."""
    if istniejace is not None and istniejace.winfo_exists():
        istniejace.aktualizuj(df)
        istniejace.deiconify()
        istniejace.lift()
        istniejace.focus_set()
        return istniejace
    return OknoStatystyk(master, df)