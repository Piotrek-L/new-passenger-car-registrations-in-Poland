"""Odczyt oryginalnych raportów PZPM/CEP. Współrzędne odpowiadają komórkom Excela."""

from pathlib import Path

import pandas as pd
from openpyxl.utils import get_column_letter


SHEETS = {
    "summary": ("Tabele zbiorcze i wykresy", "Summary table"),
    "cars": ("Samochody osobowe", "PC Ranking"),
    "individual": ("Samochody osobowe INDYW", "PC for Ind.Customers"),
    "regon": ("Samochody osobowe REGON", "PC for Business"),
}
MONTH = ("C", "F", "D")
YTD = ("P", "S", "Q")
OLD_ANNUAL = ("C", "M", "K")
YEARS = [2025, 2026]


def read_sheet(book, key):
    names = {name.strip(): name for name in book.sheet_names}
    name = next(name for name in SHEETS[key] if name in names)
    frame = book.parse(names[name], header=None)
    frame.index = range(1, len(frame) + 1)
    frame.columns = [get_column_letter(i) for i in range(1, frame.shape[1] + 1)]
    return frame


def ranking(frame, first, size, columns, years=YEARS):
    """Nazwane wiersze rankingu i osobno wiersze Pozostałe oraz Ogółem."""
    label, previous, current = columns
    last = first + size - 1
    values = frame.loc[first:last, [label, previous, current]].set_index(label)
    if values.index.hasnans:
        raise ValueError(f"Brak nazwy w rankingu od wiersza {first}")
    values.index = values.index.str.strip()
    values.index.name = "name"
    values.columns = years
    values = values.apply(pd.to_numeric, errors="raise").astype("int64")
    if not values.index.is_unique or (values < 0).any().any():
        raise ValueError(f"Nieprawidłowe dane rankingu od wiersza {first}")

    totals = frame.loc[last + 1:last + 3, [previous, current]].astype("int64")
    totals.index = ["ranked", "others", "market"]
    totals.columns = years
    pd.testing.assert_series_equal(values.sum(), totals.loc["ranked"], check_names=False)
    pd.testing.assert_series_equal(totals.loc["ranked"] + totals.loc["others"],
                                   totals.loc["market"], check_names=False)
    return values, totals


def summary_counts(frame):
    """Wiersz osobowych z tabeli zbiorczej. We wrześniu nosi nazwę PC."""
    labels = frame["B"].astype(str).str.strip().str.casefold()
    car_row = frame.loc[labels.isin(["samochody osobowe", "pc"])]
    if len(car_row) != 1:
        raise ValueError("Nie można jednoznacznie odczytać rynku osobowego")
    row = car_row.iloc[0]
    month = pd.Series([row["D"], row["C"]], index=YEARS, dtype="int64")
    ytd = (pd.Series([row["G"], row["F"]], index=YEARS, dtype="int64")
           if "G" in row.index else month.copy())
    return month, ytd


def read_months(directory, last_month=10):
    """Styczeń ma jeden ranking. W kolejnych raportach lewy blok to miesiąc, prawy to YTD."""
    directory = Path(directory)
    months, ytd, controls = {}, {}, {}
    for month in range(1, last_month + 1):
        path, = directory.glob(f"*_{month:02d}_2026.xlsx")
        with pd.ExcelFile(path) as book:
            cars = read_sheet(book, "cars")
            summary = read_sheet(book, "summary")
        monthly_values, monthly_totals = ranking(cars, 10, 50, MONTH)
        ytd_columns = MONTH if month == 1 else YTD
        ytd_values, ytd_totals = ranking(cars, 10, 50, ytd_columns)
        month_check, ytd_check = summary_counts(summary)
        pd.testing.assert_series_equal(monthly_totals.loc["market"], month_check, check_names=False)
        pd.testing.assert_series_equal(ytd_totals.loc["market"], ytd_check, check_names=False)
        months[month], ytd[month], controls[month] = monthly_values, ytd_values, month_check
        pd.testing.assert_series_equal(sum(controls.values()), ytd_check, check_names=False)
    return months, ytd, pd.DataFrame(controls).T.rename_axis("month")


def period_detail(directory, month):
    """Krajowe TOP50 marek, TOP20 modeli i rankingi obu rodzajów rejestrującego."""
    path, = Path(directory).glob(f"*_{month:02d}_2026.xlsx")
    with pd.ExcelFile(path) as book:
        cars = read_sheet(book, "cars")
        makes, make_totals = ranking(cars, 10, 50, YTD)
        models, model_totals = ranking(cars, 75, 20, YTD)
        monthly_models, _ = ranking(cars, 75, 20, MONTH)
        individual, ind_totals = ranking(read_sheet(book, "individual"), 12, 20, YTD)
        regon, reg_totals = ranking(read_sheet(book, "regon"), 12, 20, YTD)
        _, control = summary_counts(read_sheet(book, "summary"))
    previous_file, = Path(directory).glob(f"*_{month-1:02d}_2026.xlsx")
    with pd.ExcelFile(previous_file) as book:
        previous_models, _ = ranking(read_sheet(book, "cars"), 75, 20, YTD)
    # Październikowy nagłówek modeli nadal wspomina wrzesień.
    common = models.index.intersection(previous_models.index).intersection(monthly_models.index)
    pd.testing.assert_frame_equal(previous_models.loc[common] + monthly_models.loc[common],
                                  models.loc[common])
    pd.testing.assert_series_equal(make_totals.loc["market"], control, check_names=False)
    pd.testing.assert_series_equal(model_totals.loc["market"], control, check_names=False)
    segment_totals = pd.DataFrame({
        "private": ind_totals.loc["market"],
        "REGON": reg_totals.loc["market"],
    }).T
    pd.testing.assert_series_equal(segment_totals.sum(), control, check_names=False)
    return makes, make_totals, models, individual, regon, segment_totals


def october_detail(directory):
    return period_detail(directory, 10)


def annual_history(directory):
    """Bieżąca edycja roku ma pierwszeństwo. Kolumna porównawcza uzupełnia luki."""
    main, comparison = {}, {}
    for year in range(2021, 2026):
        path, = Path(directory).glob(f"*_12_{year}.xls*")
        with pd.ExcelFile(path) as book:
            frame = read_sheet(book, "cars")
        first, columns = (11, OLD_ANNUAL) if year <= 2023 else (10, YTD)
        values, totals = ranking(frame, first, 20, columns, [year - 1, year])
        values.loc["market_total"] = totals.loc["market"]
        main[year] = values[year]
        comparison[year - 1] = values[year - 1]

    history = pd.DataFrame(main)
    supplements = pd.DataFrame(comparison).reindex(columns=history.columns)
    history = history.combine_first(supplements).astype("Int64")
    # Etykiety wykresu „Porsche w Polsce”, raport PIA, strona 1.
    history.loc["PORSCHE", [2021, 2022, 2023, 2024, 2025]] = [1994, 2997, 4281, 4131, 3367]
    return history
