"""Raporty PGD (3 strony) i PIA (2 strony) według wzorów Piotra Lipińskiego.

W folderze repozytorium: python -m pip install pymupdf matplotlib pandas openpyxl
Uruchom: python generuj_raporty.py
Wejście: data/ (lub dane/), src/pzpm.py i szablony_raportow/.
Pierwsza strona każdego PDF-u to oryginalna analiza zamkniętego okresu
2021–2025. Pozostałe strony skrypt buduje z najnowszego arkusza miesięcznego.
"""

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MaxNLocator
import numpy as np
import pandas as pd
import pymupdf as pdf
from openpyxl.utils import get_column_letter
from src.pzpm import MONTH, YTD, ranking, read_sheet

ROOT = Path(__file__).resolve().parent
MONTHS = "styczeń luty marzec kwiecień maj czerwiec lipiec sierpień wrzesień październik listopad grudzień".split()
EN_MONTHS = "january february march april may june july august september october november december".split()
ROMAN = "I II III IV V VI VII VIII IX X XI XII".split()

# Listy odpowiadają oryginalnym raportom. Lista PIA zawiera 30 wybranych marek.
PGD_CHINA = ["MG", "OMODA", "BYD", "CHERY", "JAECOO", "CHANGAN"]
PGD_OTHER = ["KIA", "HYUNDAI", "DACIA", "RENAULT", "VOLVO", "CUPRA", "FORD",
             "NISSAN", "OPEL", "SUZUKI", "FIAT", "SEAT", "JEEP", "ALFA ROMEO", "MITSUBISHI", "DS"]
VW = ["VOLKSWAGEN", "SKODA", "AUDI", "SEAT", "CUPRA", "PORSCHE"]
PIA_CHINA = ["MG", "OMODA", "BYD", "CHERY", "JAECOO", "BAIC", "LEAPMOTOR"]
PIA_30 = VW + PIA_CHINA + ["TOYOTA", "BMW", "KIA", "MERCEDES-BENZ", "HYUNDAI", "DACIA",
                            "RENAULT", "VOLVO", "LEXUS", "FORD", "PEUGEOT", "MAZDA", "NISSAN",
                            "OPEL", "CITROEN", "SUZUKI", "FIAT"]
BUYERS = ["VOLKSWAGEN", "SKODA", "CUPRA", "MG", "BYD"]
MODELS = {"Kia Sportage": "KIA", "Hyundai Tucson": "HYUNDAI", "Dacia Duster": "DACIA",
          "Volvo XC60": "VOLVO", "MG HS": "MG", "Cupra Formentor": "CUPRA", "Omoda 5": "OMODA"}
CAPS = {"MG", "BYD", "CUPRA", "JAECOO", "DS", "OMODA", "CHERY", "SEAT", "BMW", "BAIC"}
NAVY, BLUE, GREEN = "#19364c", "#326e9f", "#21764e"
RED, INK, SLATE = "#913e51", "#171b1f", "#536474"
PALE, MINT, GRID = "#edf3f5", "#eaf5ee", "#dce6ea"


@dataclass
class Dane:
    plik: Path
    rok: int
    miesiac: int
    marki: pd.DataFrame
    modele: pd.DataFrame
    rynek: pd.Series
    indywidualni: pd.DataFrame
    regon: pd.DataFrame
    modele_ind: pd.DataFrame
    dostawcze: pd.DataFrame

    @property
    def okres(self):
        return "I" if self.miesiac == 1 else "I–" + ROMAN[self.miesiac - 1]

    @property
    def porownanie(self):
        return f"{self.okres} {self.rok} wobec {self.okres} {self.rok - 1}"


def najnowszy_arkusz(root):
    wzor = re.compile(r"PZPM_(?:SOiSD|PC&LCV)_(0[1-9]|1[0-2])_(\d{4})\.xlsx", re.I)
    pliki = {}
    for folder in (root / "data", root / "dane"):
        for plik in folder.glob("*.xlsx"):
            wynik = wzor.fullmatch(plik.name)
            if wynik:
                miesiac, rok = map(int, wynik.groups())
                pliki.setdefault((rok, miesiac), []).append(plik)
    if not pliki:
        raise ValueError("Brak miesięcznego arkusza PZPM w data/ lub dane/.")
    rok, miesiac = max(pliki)
    if len(pliki[rok, miesiac]) != 1:
        raise ValueError(f"Znaleziono kilka arkuszy dla {miesiac:02}/{rok}: {pliki[rok, miesiac]}")
    return pliki[rok, miesiac][0], rok, miesiac


def blok(arkusz, numer, ile, kolumny, lata, suma_kontrolna=None):
    # Wiersz z pozycją 1 wyznacza początek rankingu. Drugi ranking zawiera modele.
    nazwa, poprzedni, biezacy = kolumny
    pozycja = "B" if nazwa == "C" else "O"
    poczatki = arkusz.index[arkusz[pozycja].eq(1)].tolist()
    if len(poczatki) <= numer:
        raise ValueError("Brak początku rankingu w arkuszu.")
    start = poczatki[numer]
    naglowek = arkusz.loc[max(1, start-8):start-1, [poprzedni, biezacy]]
    # W wydaniu IX 2026 nagłówek LCV powtarza rok. Kierunek kolumn potwierdzają
    # wtedy dwie różne, niezależne sumy dla LCV w tabeli zbiorczej.
    podwojny_rok = naglowek.eq([lata[1], lata[1]]).all(axis=1).any()
    potwierdzalne = suma_kontrolna is not None and len(set(suma_kontrolna)) == 2
    if not naglowek.eq(lata).all(axis=1).any() and not (podwojny_rok and potwierdzalne):
        raise ValueError(f"Wiersz {start}: oczekiwano lat {lata}.")
    dane, sumy = ranking(arkusz, start, ile, kolumny, lata)
    if suma_kontrolna is not None and sumy.loc["market"].tolist() != suma_kontrolna:
        raise ValueError("Suma rankingu samochodów dostawczych nie zgadza się z tabelą zbiorczą.")
    dane.index = dane.index.str.replace("Š", "S").str.replace("š", "s")
    return dane, sumy.loc["market"]


def wczytaj(root):
    plik, rok, miesiac = najnowszy_arkusz(root)
    lata = [rok - 1, rok]
    kolumny = MONTH if miesiac == 1 else YTD
    with pd.ExcelFile(plik) as book:
        auta = read_sheet(book, "cars")
        podsumowanie = read_sheet(book, "summary")
        indywidualni = read_sheet(book, "individual")
        regon = read_sheet(book, "regon")
        nazwa_lcv = next((s for s in book.sheet_names if s.strip() in
                          ("Samochody dostawcze", "LCV up to 3.5t")), None)
        if not nazwa_lcv:
            raise ValueError("Brak arkusza samochodów dostawczych.")
        lcv = book.parse(nazwa_lcv, header=None)
        lcv.columns = [get_column_letter(i+1) for i in range(len(lcv.columns))]
        lcv.index = range(1, len(lcv)+1)
    naglowki = auta.loc[1:9, "D"].astype(str).str.strip().str.lower()
    if not naglowki.isin([MONTHS[miesiac-1], EN_MONTHS[miesiac-1]]).any():
        raise ValueError(f"Miesiąc w arkuszu nie zgadza się z nazwą {plik.name}.")
    marki, rynek = blok(auta, 0, 50, kolumny, lata)
    modele, razem_modele = blok(auta, 1, 20, kolumny, lata)
    ind, razem_ind = blok(indywidualni, 0, 20, kolumny, lata)
    firmy, razem_firmy = blok(regon, 0, 20, kolumny, lata)
    modele_ind, razem_modele_ind = blok(indywidualni, 1, 20, kolumny, lata)
    etykiety = podsumowanie["B"].astype(str).str.strip().str.lower()
    pola = ["D", "C"] if miesiac == 1 else ["G", "F"]
    suma_lcv = podsumowanie.loc[etykiety.isin(["lcv - total", "samochody dostawcze - razem"]), pola]
    if len(suma_lcv) != 1:
        raise ValueError("Brak sumy kontrolnej dla samochodów dostawczych.")
    dostawcze, _ = blok(lcv, 0, 20, kolumny, lata, suma_lcv.iloc[0].tolist())
    kontrola = podsumowanie.loc[etykiety.isin(["pc", "samochody osobowe"]), pola]
    if (len(kontrola) != 1 or kontrola.iloc[0].tolist() != rynek.tolist()
            or not rynek.equals(razem_modele) or not rynek.equals(razem_ind + razem_firmy)
            or not razem_ind.equals(razem_modele_ind) or (rynek <= 0).any()):
        raise ValueError("Sumy z rankingów i tabeli zbiorczej PZPM są niespójne.")
    return Dane(plik, rok, miesiac, marki, modele, rynek, ind, firmy, modele_ind, dostawcze)


def liczba(v, znak=False):
    if pd.isna(v):
        return "b.d."
    return format(v, "+,.0f" if znak else ",.0f").replace(",", " ").replace("-", "−")


def pct(v, miejsca=1, znak=True, jednostka="%"):
    if pd.isna(v):
        return "n/d"
    if round(v, miejsca) == 0:
        v, znak = 0, False
    return format(v, f"{'+' if znak else ''}.{miejsca}f").replace(".", ",").replace("-", "−") + jednostka


def dynamika(para):
    a, b = para
    return 100 * (b/a - 1) if pd.notna(a) and a > 0 else np.nan


def zmiana(para):
    a, b = para
    return b-a


def marka(s):
    return s if s in CAPS else s.title()


# Rysowanie stron. Współrzędne w punktach A4, (0, 0) w lewym górnym rogu.
def czcionki():
    dostepne = {x.name for x in font_manager.fontManager.ttflist}
    rodzina = next(f for f in ("Calibri", "Carlito", "DejaVu Sans") if f in dostepne)
    return [pdf.Font(fontfile=font_manager.findfont(font_manager.FontProperties(
        family=rodzina, weight=waga))) for waga in ("normal", "bold")]


FONTY = czcionki()


def kolor(hex_color):
    return tuple(v/255 for v in bytes.fromhex(hex_color[1:]))


def tekst(p, x, y, s, rozmiar=9, bold=False, barwa=INK, prawo=False):
    font = FONTY[int(bold)]
    s = str(s)
    if prawo:
        x -= font.text_length(s, fontsize=rozmiar)
    nazwa = "RaportBold" if bold else "RaportRegular"
    p.insert_font(fontname=nazwa, fontbuffer=font.buffer)
    p.insert_text((x, y), s, fontsize=rozmiar, fontname=nazwa, color=kolor(barwa))


def akapit(p, x, y, szer, s, rozmiar=9, bold=False, barwa=INK, interlinia=None):
    """Łamanie wierszy z uwzględnieniem rzeczywistej szerokości znaków."""
    interlinia = interlinia or rozmiar*1.25
    font = FONTY[int(bold)]
    linia = ""
    for wyraz in s.split():
        proba = (linia+" "+wyraz).strip()
        if linia and font.text_length(proba, fontsize=rozmiar) > szer:
            tekst(p, x, y, linia, rozmiar, bold, barwa)
            linia = wyraz
            y += interlinia
        else:
            linia = proba
    if linia:
        tekst(p, x, y, linia, rozmiar, bold, barwa)
    return y + interlinia


def tlo(p, x, y, szer, wys, barwa):
    p.draw_rect((x, y, x+szer, y+wys), color=None, fill=kolor(barwa))


def nowa_strona(doc, pgd, numer, stopka):
    p = doc.new_page(width=595.28, height=841.89)
    tlo(p, 0, 0, p.rect.width, 37, NAVY if pgd else "#17324d")
    naglowek = ("GRUPA PGD / PRÓBKA ANALIZY RYNKU" if pgd else
                "POLSKI RYNEK NOWYCH SAMOCHODÓW OSOBOWYCH — PRÓBKA ANALIZY")
    tekst(p, 42, 23, naglowek, 9.5, True, "#ffffff")
    p.draw_line((42, 802), (553, 802), width=.55, color=kolor(GRID))
    tekst(p, 42, 818, stopka, 7.6, barwa=SLATE)
    tekst(p, 553, 818, f"{numer} / {3 if pgd else 2}", 7.6, barwa=SLATE, prawo=True)
    return p


def wykres(p, rect, rysuj):
    # Wektorowy PDF zachowuje ostre linie i tekst przy powiększeniu.
    rect = pdf.Rect(rect)
    fig, ax = plt.subplots(figsize=(rect.width/72, rect.height/72), layout="constrained")
    fig.get_layout_engine().set(w_pad=.04, h_pad=.03)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["bottom", "left"]].set_color("#aebdc6")
    ax.tick_params(length=2.2, width=.6, colors=SLATE)
    try:
        rysuj(ax)
        bufor = BytesIO()
        fig.savefig(bufor, format="pdf")
        with pdf.open(stream=bufor.getvalue(), filetype="pdf") as wektor:
            p.show_pdf_page(rect, wektor, 0)
    finally:
        plt.close(fig)


def zakres(ax, wartosci, etykiety=.25):
    skrajne = [v for v in wartosci if pd.notna(v)] + [0]
    lo, hi = min(skrajne), max(skrajne)
    margines = max(hi-lo, 1)*etykiety
    ax.set_xlim(lo-margines if lo < 0 else 0, hi+margines)
    ax.axvline(0, color=SLATE, linewidth=.45)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",")))


def poziome(ax, nazwy, serie, formatuj, os_x, legenda=False):
    y = np.arange(len(nazwy))
    h = .32 if len(serie) > 1 else .55
    wszystkie = []
    for i, (nazwa, wartosci, barwa) in enumerate(serie):
        wszystkie.extend(wartosci)
        pozycje = y + (i-(len(serie)-1)/2)*(h+.02)
        for j, (v, poz) in enumerate(zip(wartosci, pozycje)):
            if pd.isna(v):
                ax.annotate("n/d", (0, poz), xytext=(3, 0), textcoords="offset points",
                            va="center", size=6, color=SLATE)
                continue
            c = barwa if isinstance(barwa, str) else barwa[j]
            ax.barh(poz, v, height=h, color=c)
            ax.annotate(formatuj(v), (v, poz), xytext=(2 if v >= 0 else -2, 0),
                        xycoords="data", textcoords="offset points", va="center",
                        ha="left" if v >= 0 else "right", size=6.1, color=NAVY)
    ax.set_yticks(y, nazwy)
    ax.invert_yaxis()
    zakres(ax, wszystkie, .3)
    ax.set_xlabel(os_x)
    if legenda:
        ax.legend(handles=[Patch(color=c, label=n) for n, _, c in serie], loc="lower center",
                  bbox_to_anchor=(.5, 1.01), ncol=len(serie), frameon=False, handlelength=1.5)


def pierwsza_strona(doc, root, grupa):
    plik = root / "data" / "report_templates" / f"{grupa}_2021_2025.pdf"
    if not plik.is_file():
        wzor = "Analiza_PGD_Piotr_Lipinski*.pdf" if grupa == "PGD" else "Analiza_PIA.pdf"
        oryginaly = sorted((root / "reports").glob(wzor))
        if not oryginaly:
            raise FileNotFoundError(f"Brak {plik.name} lub oryginalnego PDF-u {grupa} w raporty/.")
        plik = oryginaly[0]
    with pdf.open(plik) as zrodlo:
        doc.insert_pdf(zrodlo, from_page=0, to_page=0)


def tytul_okresu(p, d):
    s = f"Rejestracje nowych samochodów osobowych w Polsce: {d.okres} {d.rok} na tle {d.okres} {d.rok-1}"
    rozmiar = min(15, 510/FONTY[1].text_length(s, fontsize=1))
    tekst(p, 42, 65, s, rozmiar, True, NAVY)


def pgd_portfolio(doc, d):
    p = nowa_strona(doc, True, 2, f"{d.porownanie}  |  Piotr Lipiński")
    tytul_okresu(p, d)
    wyniki = d.marki.reindex(PGD_CHINA+PGD_OTHER).sort_values(d.rok, ascending=False, kind="stable")
    chiny = wyniki.loc[PGD_CHINA].sum(min_count=6)
    reszta = wyniki.loc[PGD_OTHER].sum(min_count=16)
    razem = chiny+reszta
    tekst(p, 42, 96, f"Rynek: {liczba(d.rynek.iloc[1])} aut wobec {liczba(d.rynek.iloc[0])} rok wcześniej "
          f"({pct(dynamika(d.rynek))}).", 10.6, True)
    akapit(p, 42, 109, 511, f"Krajowe rejestracje 22 marek z oferty PGD: {liczba(razem.iloc[0])} → "
           f"{liczba(razem.iloc[1])} ({pct(dynamika(razem))}). Do oceny sprzedaży i marży samej grupy "
           "potrzebne są dane wewnętrzne PGD. [1, 2]", 10)
    tekst(p, 42, 146, "24 pozycje: 22 marki analizowanego portfolio, Abarth oraz Isuzu (samochody dostawcze do 3,5 t).", 9.4)
    tlo(p, 42, 155, 511, 20, NAVY)
    kol = [47, 70, 238, 317, 391, 465, 547]
    def wiersz(y, wartosci, barwy, grube, rozm):
        for i, (x, v, c, b) in enumerate(zip(kol, wartosci, barwy, grube)):
            tekst(p, x, y, v, rozm, b, c, prawo=i >= 2)
    wiersz(168, ["Lp.", "Marka", f"{d.okres} {d.rok-1}", f"{d.okres} {d.rok}",
                  "Zmiana (szt.)", "Zmiana (%)", "Zmiana (pp)"], ["#ffffff"]*7, [True]*7, 8)
    wpisy = list(wyniki.iterrows()) + [("Abarth", d.marki.reindex(["ABARTH"]).iloc[0]),
                                        ("Isuzu (LCV)*", d.dostawcze.reindex(["ISUZU"]).iloc[0]),
                                        ("22 marki osobowe", razem)]
    for i, (nazwa, para) in enumerate(wpisy):
        suma, lcv = i == 24, i == 23
        y = 175+i*13.1
        podklad = "#deebf0" if suma else (MINT if nazwa in PGD_CHINA else (PALE if i%2 else "#ffffff"))
        tlo(p, 42, y, 511, 18 if suma else 13.1, podklad)
        a,b = para
        pola = [liczba(a), liczba(b), liczba(b-a, True), pct(dynamika(para)),
                "n/d*" if lcv else pct(zmiana(100*para/d.rynek), 2, True, "")]
        if para.isna().any():
            pola = ["b.d."]*5
        nazwa_w = marka(nazwa) if nazwa in wyniki.index else nazwa
        barwy, grube = [NAVY]*7, [suma]*7
        if nazwa in PGD_CHINA:
            for j in (1, 4, 5, 6):
                barwy[j], grube[j] = GREEN, True
        if nazwa == "VOLVO":
            barwy[1] = "#4055bb"
        if b<a:
            barwy[5] = "#a44242"
        wiersz(y+(12 if suma else 9.9), ["" if suma else str(i+1), nazwa_w]+pola, barwy, grube, 8.4)
    przewaga = zmiana(chiny) > 0 and zmiana(reszta) < 0 and zmiana(razem) > 0
    tytul = ("Wzrost sześciu marek chińskich z nadwyżką pokrył spadek pozostałych 16" if przewaga
             else "Sześć marek chińskich na tle całego analizowanego portfolio")
    tekst(p, 42, 535, tytul, 12, True, NAVY)
    tekst(p, 42, 555, "Udział w krajowym rynku", 9.5, True, NAVY)
    tekst(p, 307, 555, "Wkład w zmianę rejestracji", 9.5, True, NAVY)
    udzialy = 100*wyniki.loc[PGD_CHINA]/d.rynek
    def udzial(ax):
        serie = [(f"{d.okres} {r}", udzialy[r], c) for r,c in zip(d.rynek.index,[BLUE,GREEN])]
        poziome(ax, [marka(s) for s in PGD_CHINA], serie, lambda v:pct(v,2,False),
                "Udział w całym rynku osobowym (%)", True)
    def wklad(ax):
        poziome(ax, ["6 marek\nchińskich","Pozostałe\n16 marek","Łącznie\n22 marki"],
                [("", [zmiana(chiny), zmiana(reszta), zmiana(razem)], [GREEN, BLUE, NAVY])],
                lambda v:liczba(v,True), "Zmiana rejestracji (szt.)")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x,_:liczba(x)))
    wykres(p,(42,560,288,698),udzial)
    wykres(p,(307,560,553,698),wklad)
    s = 100*chiny/d.rynek
    akapit(p,42,711,511,f"Łączny udział sześciu marek chińskich: {pct(s.iloc[0],2,False)} → "
           f"{pct(s.iloc[1],2,False)} ({pct(zmiana(s),2,True,' pp')}). Ich wkład w zmianę rejestracji wyniósł "
           f"{liczba(zmiana(chiny),True)} aut, a pozostałych 16 marek: {liczba(zmiana(reszta),True)} aut. [1]",9)
    tlo(p,42,731,511,36,PALE)
    akapit(p,51,746,494,"Pytanie do dalszej analizy: które marki i modele najbardziej przyczyniły się do zmiany "
           f"liczby sprzedanych samochodów i łącznej marży PGD w okresie {d.porownanie}?",9)
    abarth = "Abarth poza TOP50." if "ABARTH" not in d.marki.index else "Abarth poza stałą sumą 22 marek."
    akapit(p,42,780,511,f"b.d. = brak danych; n/d = dynamika nieokreślona. {abarth} * Isuzu: dostawcze do 3,5 t, "
           f"poza sumą osobowych. Zmiana (pp): udział w rynku osobowym. [1] PZPM/CEP, {d.plik.name}. "
           f"[2] Katalog PGD, 17.11.2026. Zielone tło: sześć marek chińskich; czerwone dynamiki: spadki. "
           f"Baza porównawcza: Changan {liczba(wyniki.at['CHANGAN',d.rok-1])}, CHERY {liczba(wyniki.at['CHERY',d.rok-1])}. "
           "Obliczenia: Python (pandas). Wykresy: Matplotlib.", 7.0, interlinia=8)
    dodaj_link(p,"Katalog PGD","https://pgd.pl/kontakt/")


def dodaj_link(p, s, url):
    for rect in p.search_for(s):
        p.insert_link({"kind":pdf.LINK_URI,"from":rect,"uri":url})


def pgd_modele(doc, d):
    p = nowa_strona(doc, True, 3, f"{d.porownanie}  |  Modele i konkretne salony PGD")
    tekst(p,42,73,"Od krajowych wyników marek i modeli",17,True,NAVY)
    tekst(p,42,93,"do analizy salonów PGD",17,True,NAVY)
    modele = d.modele.reindex(MODELS)
    zmiany_modeli = modele.apply(dynamika,axis=1)
    zmiany_marek = [dynamika(d.marki.reindex([s]).iloc[0]) for s in MODELS.values()]
    tucson, sportage = zmiany_modeli["Hyundai Tucson"], zmiany_modeli["Kia Sportage"]
    komentarz = (f"Hyundai Tucson: {pct(tucson)} r/r, cała marka Hyundai: {pct(zmiany_marek[1])}. "
                 f"Kia Sportage: {pct(sportage)}, cała marka Kia: {pct(zmiany_marek[0])}.")
    if tucson > 0 > zmiany_marek[1] and sportage > zmiany_marek[0] > 0:
        komentarz = (f"Tucson zyskał {pct(tucson, znak=False)} przy spadku rejestracji Hyundaia "
                     f"o {pct(abs(zmiany_marek[1]), znak=False)}. Sportage ({pct(sportage)}) "
                     f"rósł szybciej niż cała marka Kia ({pct(zmiany_marek[0])}).")
    akapit(p,42,114,511,komentarz + f" Porównanie obejmuje {d.porownanie}. "
           "Ocena salonu wymaga wyników poszczególnych modeli i wersji. [1]",10.1)
    def model_marka(ax):
        poziome(ax, list(MODELS), [("Model",zmiany_modeli,GREEN),("Cała marka",zmiany_marek,BLUE)],
                pct, f"Zmiana rejestracji w Polsce (%), {d.porownanie}")
        punkt = dynamika(d.rynek)
        odniesienie = ax.axvline(punkt,linestyle="--",linewidth=.75,color=SLATE)
        ax.update_datalim([(punkt,0)])
        lo,hi = ax.get_xlim()
        if punkt < lo or punkt > hi:
            ax.set_xlim(min(lo,punkt)-1,max(hi,punkt)+1)
        ax.legend([odniesienie,Patch(color=GREEN),Patch(color=BLUE)],
                  [f"Rynek {pct(punkt)}","Model","Cała marka"],loc="lower center",
                  bbox_to_anchor=(.5,1.005),ncol=3,frameon=False)
    wykres(p,(42,150,553,332),model_marka)
    opis = ("Wybrane modele nie zawsze są bezpośrednimi konkurentami. Porównanie ofert wymaga danych o cenie, napędzie "
            "i wyposażeniu oraz wewnętrznych danych PGD.")
    if "Omoda 5" not in d.modele.index and "Omoda 5" in d.modele_ind.index:
        a,b = d.modele_ind.loc["Omoda 5"]
        opis += (f" Omoda 5: poza TOP20 ogółem (n/d); u klientów indywidualnych "
                 f"{liczba(a)} → {liczba(b)} ({pct(dynamika([a,b]))}).")
    elif modele.isna().any().any():
        opis += " n/d przy modelu oznacza brak pełnego porównania w krajowym TOP20 lub zerową bazę."
    akapit(p,42,346,511,opis,9)
    tekst(p,42,392,"Przykłady salonów do porównania",12.1,True,NAVY)
    akapit(p,42,406,511,"Salony wybrano na podstawie oferowanych marek. Zestawienie stanowi punkt wyjścia "
           "do porównania. Źródła marek i adresów: katalogi salonów [2, 3], stan na 17.11.2026.",9)
    tlo(p,42,424,511,23,PALE)
    for x,s in zip([48,199,334],["Salon / lokalizacja","Wybrane marki","Co sprawdzić w PGD?"]):
        tekst(p,x,439,s,8.5,True,NAVY)
    salony = [
        ("Warszawa","ul. Krasnobrodzka 5","Kia, Hyundai, Ford, Nissan, MG, CUPRA, Opel",
         "Odsetek porównywalnych ofert zakończonych zamówieniem oraz przejścia klientów między markami."),
        ("Kraków","ul. Jasnogórska 60","Hyundai, MG, Nissan, CUPRA",
         "Czy wspólna lokalizacja pomaga utrzymać klienta w Grupie?"),
        ("Sosnowiec","ul. Stawowa 2","Nissan, Mitsubishi, OMODA, JAECOO",
         "Modele SUV: utracone oferty, wersje napędów i dostępność."),
        ("BYD PGD: Rybnik / Tychy","ul. Prosta 100 / Beskidzka 51","BYD",
         "Jak rozwijała się sprzedaż po otwarciu salonów BYD w Rybniku i Tychach?")]
    for i,(miasto,adres,marki,pytanie) in enumerate(salony):
        y = 461+i*38
        tekst(p,48,y,miasto,8.4,barwa=NAVY)
        tekst(p,48,y+11,adres,8.4,barwa=NAVY)
        akapit(p,199,y,122,marki,8.5,barwa=NAVY)
        akapit(p,334,y,212,pytanie,8.5,barwa=NAVY)
        p.draw_line((42,y+23),(553,y+23),width=.45,color=kolor(GRID))
    tekst(p,42,625,"Cztery pytania do dalszej analizy",12.1,True,NAVY)
    pytania = [
        ("1. Źródła wzrostu","Jaka część wzrostu sprzedaży PGD wynikała z poprawy wyników dotychczasowych salonów, a jaka z otwarć nowych lokalizacji i przejęć?"),
        ("2. Skuteczność sprzedaży","W których salonach można zwiększyć odsetek zapytań klientów kończących się zamówieniem samochodu?"),
        ("3. Rozwój portfolio","Czy nowe marki przyciągają nowych klientów do PGD, czy klienci wybierają je zamiast innych marek Grupy?"),
        ("4. Rentowność","Które marki, modele i salony najbardziej przyczyniają się do wzrostu łącznej marży PGD, a w których wzrostowi sprzedaży towarzyszą większe rabaty?")]
    for i,(tytul,pytanie) in enumerate(pytania):
        x, y = 42+i%2*264, 646+i//2*61
        tekst(p,x,y,tytul,9.3,True)
        akapit(p,x,y+12,245,pytanie,9)
    akapit(p,42,776,511,f"[1] PZPM/CEP, {d.plik.name}, TOP20 modeli; sumy kontrolne zgodne z tabelą zbiorczą. "
           "[2] Katalog PGD, OMODA/JAECOO PGD. [3] BYD PGD. [4] Holding 1 (31.10.2026), rozbudowa sieci. "
           "Odczyt stron: 17.11.2026. Ocena salonów wymaga danych o rejestracjach, szansach CRM, stanach aut, "
           "rabatach i marży. Obliczenia: Python (pandas). Wykresy: Matplotlib.",7.1,interlinia=9)
    for s,url in [("Katalog PGD","https://pgd.pl/kontakt/"),("OMODA/JAECOO PGD","https://www.omodajaecoo.pgd.pl/kontakt/"),
                  ("BYD PGD.","https://www.byd.pgd.pl/kontakt/"),("Holding 1","https://gk.holding1.pl/inwestycje-grupy-pgd-2025-2026-nowe-salony-byd-changan-chery-omoda-jaecoo-i-kia-69-autoryzacji-dealerskich-i-plany-na-2027-rok/")]:
        dodaj_link(p,s,url)


def pia(doc, d):
    p = nowa_strona(doc,False,2,"Polski rynek nowych samochodów osobowych  |  "+d.porownanie)
    tytul_okresu(p,d)
    podtytul = "Porównanie 30 marek ze szczególnym uwzględnieniem Grupy Volkswagen i wybranych marek chińskich"
    tekst(p,42,89,podtytul,min(10.9,511/FONTY[1].text_length(podtytul,fontsize=1)),True,NAVY)
    okres_slownie = "styczeń" if d.miesiac==1 else "styczeń–"+MONTHS[d.miesiac-1]
    akapit(p,42,116,511,f"W okresie {okres_slownie} {d.rok} w Polsce zarejestrowano {liczba(d.rynek.iloc[1])} "
           f"nowych samochodów osobowych wobec {liczba(d.rynek.iloc[0])} w analogicznym okresie {d.rok-1} roku "
           f"({pct(dynamika(d.rynek))}). Tabela przedstawia te same 30 marek co w pierwotnej analizie, "
           f"uporządkowanych według liczby rejestracji w {d.okres} {d.rok}.",10)
    r = d.marki.reindex(PIA_30).sort_values(d.rok,ascending=False,kind="stable")
    for start,x in [(0,42),(15,305)]:
        tlo(p,x,154,248,14,NAVY)
        tekst(p,x+5,164,"Marka",9,barwa="#ffffff")
        for i,rok in enumerate(d.rynek.index):
            tekst(p,x+169+74*i,164,f"{d.okres} {rok}",9,barwa="#ffffff",prawo=True)
        for i,(s,para) in enumerate(r.iloc[start:start+15].iterrows()):
            y = 168+i*13.4
            if i%2==0:
                tlo(p,x,y,248,13.4,PALE)
            c = "#008080" if s in VW else ("#bc2630" if s in PIA_CHINA else ("#800080" if s=="VOLVO" else INK))
            tekst(p,x+5,y+10,marka(s) if s in VW else s,9.4,c!=INK,c)
            for k,v in enumerate(para):
                tekst(p,x+169+74*k,y+10,liczba(v),9.4,prawo=True)
    # Trzy wykresy odpowiadają trzem wykresom na drugiej stronie oryginalnego PIA.
    def udzial_vw(ax):
        vw = d.marki.reindex(VW)
        udzial = 100*vw/d.rynek
        zmiany = udzial.iloc[:,1]-udzial.iloc[:,0]
        y = np.arange(len(VW))
        ax.barh(y,zmiany,color=[GREEN if v>=0 else "#813447" for v in zmiany],height=.57)
        ax.set_yticks(y,[marka(s) for s in VW])
        ax.invert_yaxis()
        zakres(ax,zmiany,.08)
        # Dopiski w osobnej kolumnie, niezależnej od długości słupka.
        for i,(v,(_,para)) in enumerate(zip(zmiany,vw.iterrows())):
            ax.text(1.03,i,pct(v,2,True," pp")+" | "+pct(dynamika(para)),
                    transform=ax.get_yaxis_transform(),va="center",size=5.9,clip_on=False)
        ax.set_title("Wybrane marki Grupy Volkswagen – zmiana udziału w rynku\n"+d.porownanie+" (pp)")
        ax.set_xlabel("Słupki: zmiana udziału (pp)  |  Dopiski: udział i rejestracje r/r")
    wykres(p,(42,391,345,527),udzial_vw)
    def chinskie(ax):
        udzial = 100*d.marki.reindex(PIA_CHINA).sum(min_count=7)/d.rynek
        kolory = ["#9ab6cf","#d77f25"]
        ax.bar([0,1],udzial,color=kolory,width=.64)
        ax.set_xticks([0,1],[f"{d.okres} {r}" for r in udzial.index])
        ax.set_ylim(0,max([v for v in udzial if pd.notna(v)]+[1])*1.27)
        for i,v in enumerate(udzial):
            ax.annotate(pct(v,1,False) if pd.notna(v) else "b.d.",(i,0 if pd.isna(v) else v),
                        xytext=(0,3),textcoords="offset points",ha="center",size=7.1)
        ax.set_title("Siedem marek chińskich")
        ax.set_ylabel("Udział w całym rynku (%)")
    wykres(p,(358,391,553,527),chinskie)
    def klienci(ax):
        serie = [("Klienci indywidualni",d.indywidualni.reindex(BUYERS).apply(dynamika,axis=1),"#207b72"),
                 ("REGON",d.regon.reindex(BUYERS).apply(dynamika,axis=1),"#245c89")]
        poziome(ax,[marka(s) for s in BUYERS],serie,pct,"Zmiana rejestracji r/r (%)")
        ax.legend([Patch(color=c) for _,_,c in serie],[s for s,_,_ in serie],loc="upper center",
                  bbox_to_anchor=(.5,-.21),ncol=2,frameon=False)
        ax.set_title("Rejestracje według nabywcy – zmiana r/r (%)\n"+d.porownanie)
    wykres(p,(42,537,289,676),klienci)
    a = dynamika(d.indywidualni.reindex(["BYD"]).iloc[0])
    b = dynamika(d.regon.reindex(["BYD"]).iloc[0])
    akapit(p,296,575,257,f"Co mogło wpłynąć na dynamikę rejestracji BYD wśród klientów "
           f"indywidualnych ({pct(a)}) i na REGON ({pct(b)})?",9.5,True)
    akapit(p,296,623,257,"Czy wyniki Skody i BYD w obu grupach klientów mają związek z podobnymi "
           "elementami oferty? Które z nich warto sprawdzić w sprzedaży CUPRY?",9.5,True)
    pytania = [
        "1. W których salonach PIA sprzedaż poszczególnych modeli rośnie wolniej niż ich rejestracje w Polsce?",
        "2. Jak liczba zapytań od klientów i skuteczność ofert przekładają się na liczbę zamówień w PIA?",
        "3. Na którym etapie klienci PIA najczęściej rezygnują i jakie powody zapisano w CRM?",
        "4. Jak dostępność poszukiwanej wersji auta w PIA wiąże się z liczbą zamówień, czasem sprzedaży i rabatem?"]
    for i,pytanie in enumerate(pytania):
        akapit(p,48+(i%2)*265,696+(i//2)*46,240,pytanie,9.5,True)
    akapit(p,42,782,511,f"Źródło: PZPM/CEP, {d.plik.name}: samochody osobowe, klienci indywidualni i REGON. "
           "Siedem marek chińskich: MG, OMODA, BYD, CHERY, JAECOO, BAIC i Leapmotor. "
           "b.d. = brak odrębnej pozycji; n/d = brak podstaw do porównania. Obliczenia: Python (pandas). "
           "Wykresy: Matplotlib.",7.3,interlinia=8.6)


def main(root=ROOT):
    dane = wczytaj(root)
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":6.6,"axes.titlesize":7.4,
                         "axes.labelsize":6.3,"xtick.labelsize":6.1,"ytick.labelsize":6.5,
                         "legend.fontsize":6.2,"axes.linewidth":.55,"pdf.fonttype":42})
    folder = root / "reports"
    folder.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=folder) as temp:
        pliki = []
        for grupa in ("PGD","PIA"):
            with pdf.open() as raport:
                pierwsza_strona(raport,root,grupa)
                if grupa=="PGD":
                    pgd_portfolio(raport,dane)
                    pgd_modele(raport,dane)
                else:
                    pia(raport,dane)
                raport.set_metadata({"author":"Piotr Lipiński","title":f"{grupa} | {dane.porownanie}",
                                     "subject":"Krajowe rejestracje nowych samochodów osobowych w Polsce"})
                plik = Path(temp) / f"Analiza_{grupa}_{dane.rok}_{dane.miesiac:02}.pdf"
                raport.subset_fonts()
                raport.save(plik,garbage=4,deflate=True)
                pliki.append(plik)
        for plik in pliki:
            plik.replace(folder/plik.name)
            print("Zapisano:",folder/plik.name)


if __name__=="__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, StopIteration, AssertionError) as blad:
        raise SystemExit(f"Nie udało się utworzyć raportów. Sprawdź pliki PZPM i szablony. "
                         f"{type(blad).__name__}: {blad}") from blad
