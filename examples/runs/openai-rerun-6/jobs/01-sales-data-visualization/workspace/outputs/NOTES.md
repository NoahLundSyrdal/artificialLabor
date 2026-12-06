# Revenue by product

- `revenue_by_product_pie.png` — share of total revenue, with exact product totals and percentages rounded to one decimal place.
- `revenue_by_product_bar.png` — product totals ranked from highest to lowest.

Summed the supplied `revenue` field by `product_name` across all 55 rows and all regions (05 Jan 2024 – 15 Mar 2024). Surrounding whitespace in names was ignored. No currency was specified, so amounts retain the source units.

The 10 product totals reconcile to the input total of 120,822.94. Displayed percentages may not sum to exactly 100% due to rounding.

Open the PNG files directly or insert them into a report. To refresh them, run this Python script from the directory containing `inputs/sales_data.csv` with Matplotlib installed.
