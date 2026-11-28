# Power BI Guide for Beginners

Build a 4-chart fraud dashboard from this project's SQL results. No prior Power BI experience needed. Takes about 30-45 minutes.

**What you'll build:** a one-page dashboard with KPI cards, a rule-comparison chart, a fraud-rate-by-gap chart, a fraud-rate-by-hour chart and a V14 distribution chart.

## 0. Before you start

1. Install **Power BI Desktop** (free, Windows only): search "Power BI Desktop" in the Microsoft Store, or download it from Microsoft.
2. Generate the data files. In this project folder run:
   ```
   python run.py
   python export_powerbi.py
   ```
   This creates four small CSVs in the `powerbi/` folder:

   | File | What's in it |
   |---|---|
   | `rule_performance.csv` | Each detection rule: how many it flagged, frauds caught, precision %, recall % |
   | `fraud_by_gap.csv` | Fraud rate by time gap since the previous transaction |
   | `fraud_by_hour.csv` | Fraud rate for each hour (0-23) |
   | `v14_histogram.csv` | Count of transactions per V14 bin, split into Fraud / Legit |

> Why CSVs and not the database? Power BI can't open SQLite files without installing an extra driver. The SQL still does all the analysis; the CSVs just carry the results.

## 1. Load the data

1. Open Power BI Desktop. Close the welcome screen.
2. On the **Home** tab click **Get data → Text/CSV**.
3. Pick `rule_performance.csv`, then click **Load** (not "Transform").
4. Repeat for the other three CSVs.
5. Look at the **Data** pane on the right: you should now see four tables. Expand one to see its columns.

**Check the types:** click the **Table view** icon (left edge, second icon). Columns like `precision_pct` should show a decimal-number icon (Σ). If a number shows as text, click the column header, then **Column tools → Data type → Decimal number**.

## 2. Fix the sort order (one-time)

Power BI sorts text alphabetically. `fraud_by_gap` would show `0-1s, 2-5s, 6s+` correctly by luck, but the habit is worth learning:

1. In Table view, click the `gap_bucket` column in `fraud_by_gap`.
2. **Column tools → Sort by column → sort_order**.

## 3. Build the charts

Switch to **Report view** (top icon on the left edge). The big blank area is your canvas. The **Visualizations** pane (right) lists chart types; the **Data** pane lists your fields.

**General recipe:** click empty canvas → click a chart type in Visualizations → drag fields into the boxes below it (X-axis, Y-axis, etc.).

### Chart 1: Rule comparison (clustered bar chart)

1. Click empty canvas, then the **Clustered bar chart** icon.
2. From `rule_performance` drag `rule` → **Y-axis**.
3. Drag `recall_pct` and `precision_pct` → **X-axis**.
4. Turn on labels: select the chart → **Format visual** (paintbrush icon) → **Data labels → On**.
5. Add a title: **Format visual → General → Title**. Try: *Z-score rules beat LAG/LEAD rules*.

### Chart 2: Fraud rate by gap (column chart)

1. New visual → **Clustered column chart**.
2. From `fraud_by_gap` drag `gap_bucket` → **X-axis**, `fraud_rate_pct` → **Y-axis**.
3. Data labels on. Title: *Fraud rate rises with the gap*.

### Chart 3: Fraud rate by hour (column chart)

1. New visual → **Clustered column chart**.
2. From `fraud_by_hour` drag `hour` → **X-axis**, `fraud_rate_pct` → **Y-axis**.
3. If the x-axis looks odd (hour treated as a sum): click the arrow next to `hour` in the X-axis box and choose **Don't summarize**.
4. Title: *Fraud rate by hour*. Hour 2 should be the tallest bar (1.7%).

### Chart 4: V14 distribution (stacked column or area)

1. New visual → **Clustered column chart**.
2. From `v14_histogram` drag `v14_bin` → **X-axis**, `transactions` → **Y-axis**, `class` → **Legend**.
3. Legit has ~284k rows and Fraud only 492, so Fraud bars look tiny. Fix: **Format visual → Y-axis → Scale type → Log**.
4. Title: *Fraud sits in the low tail of V14*.

### KPI cards (the big numbers on top)

1. New visual → **Card**.
2. Drag `fraud_caught` from `rule_performance` into **Fields**. Click its dropdown arrow and choose **Maximum** (this gives 411, the best rule).
3. Rename the title to *Frauds caught by best rule*.
4. Repeat with `recall_pct` → **Maximum** for *Best recall %* (83.5%).

## 4. Make it look good

- **Drag and resize** visuals by their edges. Put cards on top, the rule chart under them, the other three below.
- **Colors:** select a chart → **Format visual → Visuals → Columns/Bars → Colors**. Use one color for fraud (red) and one for normal (blue) throughout.
- **Theme:** **View** tab → pick a theme.
- **Title the page:** **Insert → Text box** → type *Credit Card Fraud Detection*.
- **Align:** select several visuals (Ctrl+click) → **Format → Align**.

## 5. Add interactivity (the Power BI superpower)

Click any bar: the other charts react. Ctrl+click to select several. Click empty space to reset.
To add a filter: **Insert → Slicer**, drag `rule` into it. Now you can click a rule name and filter the page.
(Because the four tables aren't related to each other, slicers only affect charts built from the same table. That's fine for this project.)

## 6. Save and share

- **File → Save as** → `fraud_dashboard.pbix`. Commit the `.pbix` to the repo if you like (it's small since it only holds the summary tables).
- **File → Export → Export to PDF** gives a shareable snapshot.
- Take a screenshot (Win+Shift+S) for your README or portfolio.

## Troubleshooting

| Problem | Fix |
|---|---|
| Numbers show as `Sum of ...` and look wrong | Click the field's dropdown in the visual's field box and pick **Don't summarize** (for hour/bin) or the aggregation you want |
| Bars in the wrong order | Select the visual → **...** (top right of visual) → **Sort axis** → pick the field |
| Fraud bars invisible in the V14 chart | Use the **Log** Y-axis scale (step 4.3 above) |
| `Get data` can't find the CSV | Make sure you ran `python export_powerbi.py` and look in the `powerbi/` folder |
| Percent shows `12.16` not `12.16%` | The columns already hold percent values. Keep the axis title as "%" rather than formatting as a percent |

## Key terms

- **Report view / Table view / Model view:** the three icons on the left. Charts live in Report; raw data in Table; relationships between tables in Model.
- **Visual:** any chart, card or table on the canvas.
- **Field:** a column from your data.
- **Measure:** a calculation written in DAX (e.g. `Precision = DIVIDE(SUM(caught), SUM(flagged))`). Not needed here since SQL already did the math.
- **Slicer:** an on-page filter control.

## Next steps

- Try a **DAX measure**: *Modeling → New measure*, enter `Total Fraud = SUM(fraud_by_hour[fraud])`, then use it in a card. It should show 492.
- Connect Power BI to the full dataset (`data/creditcard.csv`, 150 MB) to build your own filters, though the SQL-based summary approach here is how real teams keep dashboards fast.
