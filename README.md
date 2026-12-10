# Rejestracje nowych samochodów osobowych w Polsce w 2026 roku

**Piotr Lipiński** · Styczeń–listopad 2026 na tle tego samego okresu 2025 · Pełne lata 2021–2025

[Otwórz polski notebook](rejestracje_PL.ipynb) · [Notebook po angielsku](registrations_EN.ipynb) · [English README](README.en.md)

Od stycznia do listopada 2026 r. w Polsce zarejestrowano 582 370 nowych samochodów osobowych. Rok wcześniej było ich 529 657. Rynek urósł o 52 713 aut (+10,0%). W samym listopadzie zarejestrowano 55 955 aut, o 6 934 (+14,1%) więcej niż w listopadzie 2025 r.

![Miesięczne rejestracje nowych samochodów osobowych w Polsce w 2025 i 2026 roku oraz zmiana rok do roku](figures/rejestracje_miesieczne.png)

## Co pokazują dane

- **Marki chińskie.** W Polsce zarejestrowano 79 524 auta 17 analizowanych marek, o 40 329 więcej niż rok wcześniej. Ich udział w rynku wzrósł z 7,40% do 13,66%. Odpowiadały za 76,5% wzrostu całego rynku.
- **Klienci.** Podmioty z numerem REGON zarejestrowały 385 495 aut, a klienci indywidualni 196 875. Większy wzrost odnotowano wśród klientów indywidualnych (+29 637 aut) niż wśród podmiotów z numerem REGON (+23 076).
- **Marki z oferty PGD.** Od stycznia do listopada 2026 r. w Polsce zarejestrowano **231 078 aut** 22 marek z oferty PGD, wobec 203 979 rok wcześniej. Na sześć marek chińskich przypadło **61 314 rejestracji** (o 29 741 więcej rok do roku), a na pozostałe 16 marek **169 764 rejestracje** (o 2 642 mniej).
- **Marki z oferty PIA.** W Polsce zarejestrowano 152 229 aut sześciu analizowanych marek z oferty Porsche Inter Auto, o 9 849 więcej niż rok wcześniej. Ich łączny udział w rynku spadł o 0,74 punktu procentowego.

## Materiały w repozytorium

| Materiał                                                                                      | Zawartość                                                                                                                                                                                                                 |
| ---------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [Polski notebook](rejestracje_PL.ipynb)                                                         | Ranking 50 marek, tabela pięcioletnia, analiza miesięczna, marki chińskie, grupy klientów oraz przykłady PGD i PIA. Każda tabela i każdy wykres mają zapisane wyniki.                                               |
| [Arkusze PZPM](data/)                                                                           | Pięć raportów grudniowych za lata 2021–2025 i jedenaście raportów miesięcznych za 2026 r. Źródłem są zestawienia pierwszych rejestracji opracowane przez PZPM na podstawie Centralnej Ewidencji Pojazdów (CEP). |
| [Analiza PGD](reports/Analiza_PGD_2026_11.pdf) · [Analiza PIA](reports/Analiza_PIA_2026_11.pdf) | Raporty za styczeń–listopad 2026 r. pokazują krajowe rejestracje marek z oferty obu grup dealerskich. Ocena sprzedaży i marży poszczególnych salonów wymaga ich danych wewnętrznych.                                |
| [Archiwum raportów](reports/archive/)                                                          | Oryginalny raport PGD obejmuje styczeń–październik 2026 r., a raport PIA styczeń–wrzesień 2026 r.                                                                                                                     |
| [Generator raportów PDF](raporty_PIA_PGD.py) · [Szablony](data/report_templates/)              | Generator zachowuje oryginalną pierwszą stronę każdego raportu z analizą lat 2021–2025. Kolejne strony tworzy na podstawie najnowszego arkusza PZPM.                                                                  |
| [Odczyt arkuszy](src/pzpm.py) · [Formatowanie wykresów i tabel](src/presentation.py)           | Obie wersje językowe czytają te same dane. Kod obliczeń i komentarze do wyników można edytować w wybranym notebooku.                                                                                                  |

## Uruchomienie

W głównym folderze repozytorium otwórz terminal i wykonaj poniższe polecenia w środowisku Python 3.12:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab rejestracje_PL.ipynb
```

W JupyterLab wybierz `Run → Run All Cells`, aby przeliczyć całą analizę.

### Generowanie raportów PDF

Po zainstalowaniu zależności projektu wykonaj:

```bash
python -m pip install pymupdf
python raporty_PIA_PGD.py
```

Aby przygotować raporty za kolejny miesiąc, dodaj nowy arkusz PZPM do `data/` i ponownie uruchom `python raporty_PIA_PGD.py`. Oba
PDF-y znajdziesz w `reports/`.
