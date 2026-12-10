# New passenger car registrations in Poland in 2026

**Piotr Lipiński** · January–November 2026 compared with the same months of 2025 · Full years 2021–2025

**[Open the English notebook](registrations_EN.ipynb)** · [Polish notebook](rejestracje_PL.ipynb) · [Polish README](README.md)

Poland registered **582,370** new passenger cars from January to November 2026, up **52,713 (+10.0%)** from 529,657 a year earlier. November alone accounted for 55,955 registrations, up 6,934 (+14.1%) year on year. Which months, makes and customer groups drove that increase? The analysis starts with the national market and closes with two examples of how dealers can use the figures.

![Monthly Polish passenger car registrations for 2025 and 2026 and year-on-year changes in units](figures/monthly_registrations.png)

## Findings

- **Chinese makes.** Nationwide registrations for the 17 tracked makes reached 79,524, up 40,329 year on year. Their combined market share rose from 7.40% to 13.66%. They accounted for 76.5% of total market growth.
- **Customers.** Entities with a REGON number (Poland’s business registry identifier) registered 385,495 cars. Private individuals registered 196,875. The year-on-year increase was larger among private individuals (+29,637 cars) than among REGON entities (+23,076).
- **Makes offered by PGD.** From January to November 2026, nationwide registrations for the 22 makes offered by PGD reached **231,078**, up from 203,979 a year earlier. The six Chinese makes accounted for **61,314 registrations** (up 29,741 year on year), and the other 16 accounted for **169,764** (down 2,642).
- **Makes offered by PIA.** Nationwide registrations for the six selected makes offered by Porsche Inter Auto reached 152,229, up 9,849 year on year. Their combined market share fell by 0.74 percentage points.

## Project files

| Material                                                                                     | Contents                                                                                                                                                                                         |
| -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| [English notebook](registrations_EN.ipynb)                                                    | The full top-50 make ranking, a five-year table, monthly trends, Chinese makes, customer groups and the PGD and PIA cases. Every table and figure has saved output.                              |
| [PZPM workbooks](data/)                                                                       | Five December releases for 2021–2025 and eleven monthly releases for 2026. The figures are first registrations from Poland’s Central Register of Vehicles (CEP), as reported by PZPM.          |
| [PGD report](reports/Analiza_PGD_2026_11.pdf) · [PIA report](reports/Analiza_PIA_2026_11.pdf) | Both reports are in Polish and cover nationwide registrations for makes offered by the two dealer groups in January–November 2026. Dealership-level sales and margins require internal records. |
| [Report archive](reports/archive/)                                                            | The original PGD report covers January–October 2026. The original PIA report covers January–September 2026.                                                                                    |
| [PDF report generator](raporty_PIA_PGD.py) · [Templates](data/report_templates/)              | The generator keeps each report’s original opening page covering 2021–2025 and builds the remaining pages from the latest PZPM workbook.                                                       |
| [Excel reader](src/pzpm.py) · [Table and chart formatting](src/presentation.py)               | Both editions read the same data. The analytical calculations and interpretations can be edited in either notebook.                                                                              |

## Running the project

[Open the English notebook on GitHub](registrations_EN.ipynb) to view the saved tables and charts

### Rerunning the analysis

Open a terminal in the repository root and run these commands in a Python 3.12 environment:

```bash
python -m pip install -r requirements.txt
python -m jupyterlab registrations_EN.ipynb
```

### Generating the PDF reports

After installing the project dependencies, run:

```bash
python -m pip install pymupdf
python raporty_PIA_PGD.py
```

To generate reports for the next month, add the new PZPM workbook to `data/` and rerun `python raporty_PIA_PGD.py`. The script saves both Polish-language reports in `reports/`, with the year and month in each filename.
