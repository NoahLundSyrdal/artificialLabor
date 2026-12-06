from pathlib import Path
from collections import defaultdict
from datetime import date
from decimal import Decimal
import csv
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter


def main():
    source = Path("inputs/sales_data.csv")
    out = Path("outputs")
    out.mkdir(parents=True, exist_ok=True)

    revenues = defaultdict(Decimal)
    dates = []
    row_total = Decimal(0)
    with source.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        assert {"product_name", "revenue", "date"} <= set(reader.fieldnames or [])
        for row in reader:
            name = row["product_name"].strip()
            value = Decimal(row["revenue"].strip())
            assert name and value.is_finite(), f"Invalid data on line {reader.line_num}"
            revenues[name] += value
            row_total += value
            dates.append(date.fromisoformat(row["date"]))

    ranked = sorted(revenues.items(), key=lambda pair: (-pair[1], pair[0]))
    assert ranked and sum(revenues.values()) == row_total
    assert row_total > 0 and min(revenues.values()) >= 0, "Invalid pie chart totals"
    names = [name for name, _ in ranked]
    amounts = [v for _, v in ranked]
    values = list(map(float, amounts))
    shares = [float(v / row_total) for v in amounts]
    colors = [plt.get_cmap("tab10")(i % 10) for i in range(len(names))]
    period = f"{min(dates):%d %b %Y} – {max(dates):%d %b %Y}"
    ink = "#182c40"
    muted = "#526577"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "text.color": ink, "axes.labelcolor": muted,
                         "xtick.color": muted, "ytick.color": ink})

    def page(title, subtitle):
        fig = plt.figure(figsize=(12, 7), facecolor="white")
        fig.text(.055, .943, "SALES ANALYSIS", color="#19726b",
                 weight="bold", size=10)
        fig.text(.055, .867, title, weight="bold", size=25)
        fig.text(.055, .817, subtitle, color=muted, size=12)
        fig.text(.055, .038, f"Source: {source.name}   |   {period}", color=muted, size=10)
        return fig

    def save(fig, filename):
        path = out / filename
        fig.savefig(path, dpi=180, facecolor="white")
        plt.close(fig)
        with path.open("rb") as f:
            assert f.read(8) == b"\x89PNG\r\n\x1a\n"
        return path

    fig = page("Revenue distribution by product",
               "Each slice represents one product’s share of total recorded revenue.")
    ax = fig.add_axes([.04, .12, .48, .64])
    wedges, _ = ax.pie(values, colors=colors, startangle=90, counterclock=False,
                       wedgeprops={"width": .46, "edgecolor": "white", "linewidth": 1.6})
    ax.text(0, .09, "TOTAL REVENUE", ha="center", va="center", size=10, color=muted)
    ax.text(0, -.09, f"{row_total:,.2f}", ha="center", va="center",
            size=18, weight="bold")
    assert len(wedges) == len(ranked)
    for wedge, share in zip(wedges, shares):
        assert math.isclose(abs(wedge.theta2 - wedge.theta1) / 360, share, abs_tol=1e-6)
    legend = fig.add_axes([.54, .13, .41, .62])
    legend.set_xlim(0, 1)
    legend.set_ylim(0, 1)
    legend.axis("off")
    for x, label, align in [(.07, "PRODUCT", "left"), (.79, "REVENUE", "right"),
                            (1, "SHARE", "right")]:
        legend.text(x, .97, label, ha=align, size=9, weight="bold", color=muted)
    legend.axhline(.94, color="#cbd5dc", lw=1)
    for i, (name, v) in enumerate(ranked):
        y = .94 - (i + .5) * .92 / len(ranked)
        legend.scatter(.021, y, s=80, marker="s", color=colors[i])
        legend.text(.07, y, name, va="center")
        legend.text(.79, y, f"{v:,.2f}", ha="right", va="center")
        legend.text(1, y, f"{shares[i]:.1%}", ha="right", va="center", color=muted)
    pie = save(fig, "revenue_by_product_pie.png")

    fig = page("Revenue by product",
               f"{len(names)} products ranked by revenue   |   Total revenue: {row_total:,.2f}")
    ax = fig.add_axes([.21, .17, .74, .58])
    bars = ax.barh(names, values, color=colors, height=.64)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) * 1.20)
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.set_xlabel("Revenue")
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#dce3e7", linewidth=.8)
    ax.tick_params(length=0, pad=7)
    for spine in ax.spines.values():
        spine.set_visible(False)
    assert len(bars) == len(revenues)
    for bar, v in zip(bars, amounts):
        assert bar.get_width() == float(v)
        ax.annotate(f"{v:,.2f}", (bar.get_width(), bar.get_y() + bar.get_height()/2),
                    xytext=(6, 0), textcoords="offset points", va="center", size=10)
    bar_file = save(fig, "revenue_by_product_bar.png")

    notes = out / "NOTES.md"
    notes.write_text(
        "# Revenue by product\n\n"
        f"- `{pie.name}` — share of total revenue, with exact product totals and "
        "percentages rounded to one decimal place.\n"
        f"- `{bar_file.name}` — product totals ranked from highest to lowest.\n\n"
        f"Summed the supplied `revenue` field by `product_name` across all {len(dates)} "
        f"rows and all regions ({period}). Surrounding whitespace in names was ignored. "
        "No currency was specified, so amounts retain the source units.\n\n"
        f"The {len(names)} product totals reconcile to the input total of {row_total:,.2f}. "
        "Displayed percentages may not sum to exactly 100% due to rounding.\n\n"
        "Open the PNG files directly or insert them into a report. To refresh them, "
        "run this Python script from the directory containing `inputs/sales_data.csv` "
        "with Matplotlib installed.\n", encoding="utf-8")
    assert all(p.is_file() and p.stat().st_size > 0 for p in (pie, bar_file, notes))
    print(f"Wrote two charts and NOTES.md to {out}/ | {len(names)} products | "
          f"Total revenue: {row_total:,.2f}")


if __name__ == "__main__":
    main()
