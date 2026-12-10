"""Shared chart and table formatting for the two editions of the analysis."""

from html import escape

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from IPython.display import display
from matplotlib.ticker import FuncFormatter, MaxNLocator


CURRENT = "teal"
PRIOR = "slategray"
FALL = "sienna"
BLUE = "steelblue"
INK = "darkslategray"
MAKE_NAMES = {
    "SKODA": "Skoda", "TOYOTA": "Toyota", "KIA": "Kia", "VOLKSWAGEN": "Volkswagen",
    "FORD": "Ford", "HYUNDAI": "Hyundai", "CITROEN": "Citroën", "AUDI": "Audi",
    "MERCEDES-BENZ": "Mercedes-Benz", "PORSCHE": "Porsche", "RENAULT": "Renault",
    "VOLVO": "Volvo", "DACIA": "Dacia", "MAZDA": "Mazda", "LEXUS": "Lexus",
    "PEUGEOT": "Peugeot", "NISSAN": "Nissan", "SUZUKI": "Suzuki", "MITSUBISHI": "Mitsubishi",
    "HONDA": "Honda", "FIAT": "Fiat", "OPEL": "Opel", "JEEP": "Jeep", "LAND ROVER": "Land Rover",
    "ALFA ROMEO": "Alfa Romeo", "SUBARU": "Subaru", "TESLA": "Tesla",
}
HEADERS = {
    "pl": {"rank": "Lp.", "delta": "Zmiana\n(szt.)", "yoy": "Zmiana r/r\n(%)",
           "share_25": "Udział 2025\n(%)", "share_26": "Udział 2026\n(%)",
           "pp": "Zmiana udziału\n(pkt proc.)", "growth_part": "Wkład we wzrost\nrynku (%)",
           "basket": "W analizie\nPGD"},
    "en": {"rank": "Rank", "delta": "Change\n(units)", "yoy": "YoY change\n(%)",
           "share_25": "2025 share\n(%)", "share_26": "2026 share\n(%)",
           "pp": "Share change\n(pp)", "growth_part": "Share of market\ngrowth (%)",
           "basket": "In the\nPGD case"},
}


def chart_style():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "text.color": INK,
        "axes.labelcolor": INK, "axes.edgecolor": "silver", "axes.titlecolor": INK,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "axes.titlesize": 11, "axes.titleweight": "bold", "xtick.color": INK,
        "ytick.color": INK, "grid.color": "gainsboro", "grid.linewidth": 0.65,
        "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
        "figure.dpi": 112, "savefig.dpi": 128,
    })


class ReportStyle:
    def __init__(self, language, last_month=10):
        self.headers = HEADERS[language]
        self.polish = language == "pl"
        self.months = (["sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź"]
                       if self.polish else
                       ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"])
        if last_month == 11:
            self.months.append("lis" if self.polish else "Nov")
        self.change_label = "Zmiana (szt.)" if self.polish else "Change (units)"
        self.footer = ("PZPM / CEP   ·   Polska   ·   styczeń–październik 2025 i 2026"
                       if self.polish else
                       "PZPM / CEP   ·   Poland   ·   January–October 2025 and 2026")

        if last_month == 11:
            self.footer = self.footer.replace("październik", "listopad").replace("October", "November")

    def name(self, key):
        pretty = MAKE_NAMES.get(key, str(key))
        if not self.polish and pretty == "Mercedes-Benz Klasa GLC":
            return "Mercedes-Benz GLC"
        return pretty

    def integer(self, value, signed=False):
        spec = "+,.0f" if signed and value != 0 else ",.0f"
        number = format(value, spec).replace("-", "−")
        return number.replace(",", " ") if self.polish else number

    def decimal(self, value, places=1, signed=False):
        sign = "+" if signed and value > 0 else ""
        number = (sign + f"{value:.{places}f}").replace("-", "−")
        return number.replace(".", ",") if self.polish else number

    def cell_value(self, value, column):
        if pd.isna(value):
            if column == "yoy":
                return "n/d" if self.polish else "n.m."
            return "b.d." if self.polish else "n.a."
        if column in ("yoy", "pp"):
            return self.decimal(value, 2 if column == "pp" else 1, signed=True)
        if column in ("share_25", "share_26", "growth_part"):
            return self.decimal(value, 1 if column == "growth_part" else 2)
        if isinstance(value, (int, float, np.number)):
            return self.integer(value, signed=(column == "delta"))
        return str(value)

    def table(self, frame, index_label=None, bold=(), labels=None):
        headings = {**self.headers, **(labels or {})}
        first_heading = index_label or ("Marka" if self.polish else "Make")
        formatted = pd.DataFrame(
            {col: [self.cell_value(v, col) for v in frame[col]] for col in frame}, index=frame.index
        )
        titles = [first_heading] + [str(headings.get(c, c)) for c in frame]
        padding = "padding:5px 9px;border-bottom:1px solid gainsboro;"
        head = "".join(
            '<th style="background-color:silver;color:black;text-align:left;' + padding + '">'
            + escape(title).replace("\n", "<br>") + "</th>" for title in titles
        )
        rows = []
        for row_no, (idx, values) in enumerate(formatted.iterrows()):
            strong = idx in bold
            background = "honeydew" if strong else ("whitesmoke" if row_no % 2 else "white")
            weight = "bold" if strong else "normal"
            fields = [self.name(idx), *values]
            cells = []
            for i, val in enumerate(fields):
                align = "left" if i == 0 else "right"
                color = INK
                if i and frame.columns[i - 1] in ("delta", "pp", "yoy"):
                    if val.startswith("−"):
                        color = "maroon"
                    elif val.startswith("+"):
                        color = CURRENT
                cells.append(f'<td style="{padding}text-align:{align};color:{color};'
                             f'font-weight:{weight};white-space:nowrap">{escape(val)}</td>')
            rows.append(f'<tr style="background:{background}">' + "".join(cells) + "</tr>")
        markup = ('<div style="overflow-x:auto"><table style="border-collapse:collapse;'
                  'font-variant-numeric:tabular-nums;font-size:0.90em"><thead><tr>' + head
                  + "</tr></thead><tbody>" + "".join(rows) + "</tbody></table></div>")
        formatted.index = formatted.index.map(self.name)
        formatted.index.name = first_heading
        formatted.columns = [s.replace("\n", " ") for s in titles[1:]]
        display({"text/html": markup, "text/plain": formatted.to_string()}, raw=True)

    def figure(self, title, subtitle, *, rows=1, cols=1, height=5.4, ratios=None, sharex=False):
        fig = plt.figure(figsize=(10.5, height), layout="constrained")
        grid = fig.add_gridspec(3, 1, height_ratios=[0.72, height - 1.05, 0.23])
        header = fig.add_subplot(grid[0])
        header.set_axis_off()
        header.text(0, 0.78, title, fontsize=16, fontweight="bold", va="center",
                    transform=header.transAxes)
        header.text(0, 0.28, subtitle, fontsize=10.5, va="center", transform=header.transAxes)
        panels = grid[1].subgridspec(rows, cols, height_ratios=ratios)
        axes = []
        for i in range(rows * cols):
            axes.append(fig.add_subplot(panels[i // cols, i % cols],
                                        sharex=axes[0] if sharex and axes else None))
        foot = fig.add_subplot(grid[2])
        foot.set_axis_off()
        foot.axhline(0.94, color="silver", linewidth=0.7)
        foot.text(0, 0.25, self.footer, fontsize=8, va="center", transform=foot.transAxes)
        foot.text(1, 0.25, "Piotr Lipiński", ha="right", va="center", fontsize=8,
                  transform=foot.transAxes)
        return fig, axes

    def units_axis(self, ax, axis="y"):
        ticker = ax.yaxis if axis == "y" else ax.xaxis
        ticker.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ticker.set_major_formatter(FuncFormatter(lambda value, pos: self.integer(value)))
        ax.grid(axis=axis)

    def bars(self, ax, values, *, colors=None, signed=True, xlabel=None):
        if colors is None:
            colors = [CURRENT if value >= 0 else FALL for value in values]
        marks = ax.barh(range(len(values)), values, color=colors, height=0.42 if len(values) < 4 else 0.6)
        ax.set_yticks(range(len(values)), [self.name(x) for x in values.index])
        ax.invert_yaxis()
        ax.tick_params(axis="y", length=0)
        low, high = min(0, values.min()), max(0, values.max())
        span = max(high - low, 1)
        ax.set_xlim(low - (0.19 * span if low < 0 else 0), high + 0.22 * span)
        ax.axvline(0, color="dimgray", linewidth=0.8)
        ax.bar_label(marks, labels=[self.integer(v, signed=signed) for v in values],
                     label_type="edge", padding=3, fontsize=8)
        ax.set_xlabel(xlabel or self.change_label)
        self.units_axis(ax, "x")

    def year_lines(self, ax, data):
        for year, color, style in [(2025, PRIOR, "--"), (2026, CURRENT, "-")]:
            ax.plot(data.index, data[year], marker="o", linestyle=style, label=str(year),
                    color=color, linewidth=2.1, markersize=5,
                    markerfacecolor="white" if year == 2025 else color)
        ax.set_xticks(range(1, len(self.months) + 1), self.months)
        ax.legend(ncols=2, loc="upper left")
        ax.grid(axis="y")
