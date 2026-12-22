"""Ukryty dodatek: prosta gra w dinozaura (w stylu gry z przeglądarki Chrome).
Cała grafika jest rysowana prostokątami, bez żadnych plików z obrazkami."""
import random
import tkinter as tk

TLO = "#2b2b2b"
KOLOR_DINO = "#4a9eff"        # kolor akcentu programu
KOLOR_PRZESZKODY = "#e8e8e8"
KOLOR_TEKSTU = "#a0a0a0"
KOLOR_CHMUR = "#3d3d3d"

KROK_MS = 16                  # ok. 60 klatek na sekundę
GRAWITACJA = 0.9
SILA_SKOKU = -15.5
PREDKOSC_START = 7.0
PREDKOSC_MAKS = 13.0
POZIOM_ZIEMI = 40             # odległość linii ziemi od dolnej krawędzi (px)
DINO_X = 70                   # stała pozycja dinozaura w poziomie
DINO_W, DINO_H = 44, 48

# części ciała (x1, y1, x2, y2) względem lewego górnego rogu dinozaura
CZESCI = [(20, 0, 44, 16),    # głowa
          (8, 12, 30, 38),    # korpus
          (0, 16, 10, 24),    # ogon
          (28, 26, 36, 30),   # ręka
          (34, 4, 38, 8)]     # oko (w kolorze tła)
OKO = 4


class DinoGame(tk.Canvas):
    def __init__(self, master):
        super().__init__(master, bg=TLO, highlightthickness=0, takefocus=0)
        self._job = None
        self.dziala = False
        self.koniec = False
        self.rekord = 0
        self.baner = ""
        self._gotowa = False
        self.W = self.H = 0
        self.dy = 0.0
        self.bind("<Configure>", self._on_configure)

    # ---------- sterowanie z zewnątrz ----------
    def start(self):
        """Rozpoczyna nową grę (wywołaj po pokazaniu widgetu na ekranie)."""
        self.stop()
        self.baner = ""
        self.update_idletasks()
        self._reset()
        self.dziala = True
        self._planuj()

    def stop(self):
        """Zatrzymuje pętlę gry (np. po ukryciu widgetu)."""
        self.dziala = False
        if self._job is not None:
            self.after_cancel(self._job)
            self._job = None

    def skok(self):
        """Skok dinozaura; po przegranej uruchamia grę od nowa."""
        if self.koniec:
            self.start()
        elif self.dziala and self.dy == 0:
            self.vy = SILA_SKOKU

    def komunikat(self, tekst):
        """Napis na górze planszy (np. informacja, że dane są gotowe)."""
        self.baner = tekst
        self._rysuj_baner()

    # ---------- przygotowanie planszy ----------
    def _reset(self):
        self.delete("all")
        self.W = max(self.winfo_width(), 300)
        self.H = max(self.winfo_height(), 180)
        self.ziemia = self.H - POZIOM_ZIEMI
        self.dy = 0.0
        self.vy = 0.0
        self.klatka = 0
        self.punkty = 0.0
        self.predkosc = PREDKOSC_START
        self.do_nastepnej = self.predkosc * 45
        self.przeszkody = []
        self.koniec = False

        self.create_line(0, self.ziemia, 6000, self.ziemia,
                         fill=KOLOR_TEKSTU, width=2, tags="scena")
        self.chmury = []
        for _ in range(3):
            x = random.randint(0, self.W)
            y = random.randint(24, max(40, self.ziemia - 90))
            self.chmury.append(self.create_oval(x, y, x + 64, y + 18,
                                                fill=KOLOR_CHMUR, outline="", tags="scena"))

        self._czesci = [self.create_rectangle(0, 0, 0, 0, outline="",
                                              fill=TLO if i == OKO else KOLOR_DINO)
                        for i in range(len(CZESCI))]
        self._nogi = [self.create_rectangle(0, 0, 0, 0, fill=KOLOR_DINO, outline="")
                      for _ in range(2)]
        self._wynik = self.create_text(self.W - 16, 16, anchor="ne", fill=KOLOR_TEKSTU,
                                       font=("Consolas", 14, "bold"), tags="prawo")
        self.create_text(self.W / 2, self.ziemia / 2, fill=KOLOR_TEKSTU,
                         text="Spacja lub strzałka w górę = skok",
                         font=("Segoe UI", 14), tags=("wx", "podpowiedz"))
        self._gotowa = True
        self._rysuj_baner()
        self._rysuj()

    def _rysuj_baner(self):
        self.delete("baner")
        if self.baner and self._gotowa:
            self.create_text(self.W / 2, 18, text=self.baner, fill=KOLOR_DINO,
                             font=("Segoe UI", 12, "bold"), tags=("baner", "wx"))

    def _dodaj_przeszkode(self):
        """Kaktus: 1 do 3 pni z ramionami, losowa wysokość."""
        sztuk = random.choice([1, 1, 2, 3])
        h = random.choice([36, 46, 56])
        x = self.W + 20
        ids = []
        for i in range(sztuk):
            xi = x + i * 16
            yr = self.ziemia - h * 0.65
            ids.append(self.create_rectangle(xi, self.ziemia - h, xi + 12, self.ziemia,
                                             fill=KOLOR_PRZESZKODY, outline="", tags="scena"))
            ids.append(self.create_rectangle(xi - 6, yr, xi, yr + 6,
                                             fill=KOLOR_PRZESZKODY, outline="", tags="scena"))
            ids.append(self.create_rectangle(xi - 6, yr - 10, xi - 2, yr + 6,
                                             fill=KOLOR_PRZESZKODY, outline="", tags="scena"))
        self.przeszkody.append({"ids": ids, "x": x, "w": 16 * sztuk - 4, "h": h})

    # ---------- pętla gry ----------
    def _planuj(self):
        self._job = self.after(KROK_MS, self._krok)

    def _krok(self):
        self._job = None
        if not self.dziala:
            return
        self.klatka += 1
        self.vy += GRAWITACJA
        self.dy += self.vy
        if self.dy >= 0:
            self.dy = self.vy = 0.0
        self.predkosc = min(PREDKOSC_MAKS, self.predkosc + 0.003)
        self.punkty += self.predkosc * 0.04
        if self.klatka == 150:
            self.delete("podpowiedz")

        # nowe przeszkody: odstęp rośnie z prędkością, żeby zawsze dało się przeskoczyć
        self.do_nastepnej -= self.predkosc
        if self.do_nastepnej <= 0:
            self._dodaj_przeszkode()
            self.do_nastepnej = self.predkosc * random.randint(40, 75)

        for o in self.przeszkody[:]:
            for i in o["ids"]:
                self.move(i, -self.predkosc, 0)
            o["x"] -= self.predkosc
            if o["x"] + o["w"] < -40:
                for i in o["ids"]:
                    self.delete(i)
                self.przeszkody.remove(o)
            elif self._kolizja(o):
                self._koniec_gry()
                return

        for c in self.chmury:
            self.move(c, -1, 0)
            if self.coords(c)[2] < 0:
                self.move(c, self.W + 120, 0)

        self._rysuj()
        self._planuj()

    def _kolizja(self, o):
        dx1, dx2 = DINO_X + 10, DINO_X + DINO_W - 4
        dy1 = self.ziemia - DINO_H + self.dy + 4
        dy2 = self.ziemia + self.dy - 2
        ox1, ox2 = o["x"] + 2, o["x"] + o["w"] - 2
        oy1, oy2 = self.ziemia - o["h"] + 2, self.ziemia
        return dx1 < ox2 and dx2 > ox1 and dy1 < oy2 and dy2 > oy1

    def _koniec_gry(self):
        self.dziala = False
        self.koniec = True
        self.rekord = max(self.rekord, int(self.punkty))
        self._rysuj()
        self.create_text(self.W / 2, self.ziemia / 2 - 14, text="KONIEC GRY",
                         fill=KOLOR_PRZESZKODY, font=("Segoe UI", 24, "bold"), tags="wx")
        self.create_text(self.W / 2, self.ziemia / 2 + 20, fill=KOLOR_TEKSTU,
                         text="Spacja = jeszcze raz   Esc = wróć do listy",
                         font=("Segoe UI", 12), tags="wx")

    def _rysuj(self):
        x0, y0 = DINO_X, self.ziemia - DINO_H + self.dy
        for item, (a, b, c, d) in zip(self._czesci, CZESCI):
            self.coords(item, x0 + a, y0 + b, x0 + c, y0 + d)
        # nogi: w powietrzu obie wyprostowane, na ziemi biegną na zmianę
        if self.dy < 0:
            dol = (48, 48)
        else:
            dol = (48, 44) if (self.klatka // 5) % 2 == 0 else (44, 48)
        for item, (a, c), d in zip(self._nogi, ((10, 17), (20, 27)), dol):
            self.coords(item, x0 + a, y0 + 38, x0 + c, y0 + d)
        self.itemconfig(self._wynik,
                        text=f"HI {int(self.rekord):05d}   {int(self.punkty):05d}")

    def _on_configure(self, e):
        """Zmiana rozmiaru okna w trakcie gry: przesuwa ziemię i centruje napisy."""
        if not self._gotowa:
            return
        dh = e.height - self.H
        if dh:
            self.move("scena", 0, dh)
            self.ziemia += dh
            self.H = e.height
        self.W = e.width
        for i in self.find_withtag("wx"):
            self.coords(i, self.W / 2, self.coords(i)[1])
        for i in self.find_withtag("prawo"):
            self.coords(i, self.W - 16, self.coords(i)[1])
