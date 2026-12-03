# New passenger car registrations in Poland in 2026

**Piotr Lipiński** · January–October 2026 compared with the same months of 2025 · Full years 2021–2025

**[Open the English notebook](registrations_EN.ipynb)** · [Polish notebook](rejestracje_PL.ipynb) · [Polish README](README.md)

Poland registered **526,415** new passenger cars from January to October 2026, an increase of **45,779 cars (+9.5%)** year on year. Which months, makes and customer groups drove that increase? The analysis starts with the national market and closes with two examples of how dealers can use the figures.

![Monthly Polish passenger car registrations for 2025 and 2026 and year-on-year changes in units](wykresy/monthly_registrations.png)

## Findings

- **Chinese makes.** The 17 tracked makes grew from **7.10% to 13.60%** of the market. Their 37,498 additional registrations represented **81.9% of national growth**.
- **Customers.** REGON entities registered **349,118 cars**. Private individuals contributed the larger year-on-year gain, adding **25,300** registrations compared with **20,479** for REGON entities.
- **PGD portfolio.** Across the 22 makes in the case study, six Chinese makes gained **27,550** Polish registrations, while the other 16 lost **3,141** combined.

## Project files

| Material | Contents |
|---|---|
| [English notebook](registrations_EN.ipynb) | The full top-50 make ranking, a five-year table, monthly trends, Chinese makes, customer groups and the PGD and PIA cases. Every table and figure has saved output. |
| [PZPM workbooks](dane/) | Five December releases for 2021–2025 and ten monthly releases for 2026. The figures are first registrations from Poland’s Central Register of Vehicles (CEP), as reported by PZPM. |
| [PGD report](raporty/Analiza_PGD_Piotr_Lipinski.pdf) · [PIA report](raporty/Analiza_PIA.pdf) | Original reports in Polish. PGD covers January–October and PIA covers January–September. The notebooks use January–October for both. Dealership-level sales and margins require internal records. |
| [Excel reader](src/pzpm.py) · [Table and chart formatting](src/presentation.py) | Both editions read the same data. The analytical calculations and interpretations can be edited in either notebook. |

## Running locally

GitHub displays the notebook with its saved outputs. To recalculate the analysis, open a terminal in the extracted folder containing this README, using a Python 3.12 environment.

```bash
python -m pip install -r requirements.txt
python -m jupyterlab registrations_EN.ipynb
```

In JupyterLab, restart the kernel and run all cells. Section 2 saves the English monthly chart displayed above.
