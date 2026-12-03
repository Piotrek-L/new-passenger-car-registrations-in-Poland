# Rejestracje nowych samochodów osobowych w Polsce w 2026 roku

**Piotr Lipiński** · Styczeń–październik 2026 na tle tego samego okresu 2025 · Pełne lata 2021–2025

**[Otwórz polski notebook](rejestracje_PL.ipynb)** · [Notebook w języku angielskim](registrations_EN.ipynb) · [English README](README.en.md)

W Polsce zarejestrowano **526 415** nowych samochodów osobowych od stycznia do października 2026 r., o **45 779 aut (+9,5%)** więcej niż rok wcześniej. Które miesiące, marki i grupy klientów odpowiadały za ten wzrost? Analiza zaczyna się od rynku krajowego i kończy dwoma przykładami wykorzystania tych danych przez dealera.

![Liczba rejestracji w poszczególnych miesiącach 2025 i 2026 roku oraz zmiana w sztukach rok do roku](wykresy/rejestracje_miesieczne.png)

## Co pokazują dane

- **Marki chińskie.** Udział 17 analizowanych marek wzrósł z **7,10% do 13,60%**. Ich dodatkowe 37 498 rejestracji stanowiło **81,9% przyrostu całego rynku**.
- **Klienci.** Na REGON zarejestrowano **349 118 aut**. Klienci indywidualni wnieśli większy przyrost rok do roku, o **25 300** wobec **20 479** na REGON.
- **Portfolio PGD.** W krajowych rejestracjach 22 marek z oferty grupy sześć marek chińskich zyskało **27 550 aut**, a pozostałe 16 łącznie straciło **3 141**.

## Materiały w repozytorium

| Materiał | Zawartość |
|---|---|
| [Polski notebook](rejestracje_PL.ipynb) | Pełny ranking 50 marek, tabela pięcioletnia, analiza miesięczna, marki chińskie, grupy klientów oraz przykłady PGD i PIA. Każda tabela i każdy wykres mają zapisane wyniki. |
| [Arkusze PZPM](dane/) | Pięć raportów grudniowych za lata 2021–2025 i dziesięć raportów miesięcznych za 2026 r. Źródłem są pierwsze rejestracje według Centralnej Ewidencji Pojazdów. |
| [Analiza PGD](raporty/Analiza_PGD_Piotr_Lipinski.pdf) · [Analiza PIA](raporty/Analiza_PIA.pdf) | Oryginalne raporty w PDF. Analiza PGD obejmuje I–X, a PIA obejmuje I–IX. W notebookach oba przypadki są przeliczone za I–X. Sprzedaż i marża konkretnych salonów wymagają ich danych wewnętrznych. |
| [Odczyt arkuszy](src/pzpm.py) · [Formatowanie wykresów i tabel](src/presentation.py) | Obie wersje językowe czytają te same dane. Kod obliczeń i komentarze do wyników można edytować w wybranym notebooku. |

## Uruchomienie

Na GitHubie notebook można przeczytać z zapisanymi wynikami. Do ponownego wykonania otwórz terminal w rozpakowanym folderze z tym README i użyj środowiska Python 3.12.

```bash
python -m pip install -r requirements.txt
python -m jupyterlab rejestracje_PL.ipynb
```

W JupyterLab uruchom ponownie jądro i wykonaj wszystkie komórki od początku. Rozdział 2 zapisuje polski wykres miesięczny wyświetlany powyżej.
