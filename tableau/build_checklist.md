# Tableau build checklist

How the two dark dashboards were built from the Phase 3 outputs, recorded so the workbook can be rebuilt from scratch. Target is Tableau Public 2026.2. Every chart binds to exactly one pre-aggregated CSV in `data/processed/analysis/`, so there is no many-to-many fan-out and no need to model relationships inside Tableau.

Live result: https://public.tableau.com/app/profile/gilbert.immanuel3630/viz/AnimeAnalyticsDashboard_17841098061660/Overview

The build settled on eight charts across two tabs. A monthly release radial and a score histogram were specced but cut, since the radial cost more effort than its message was worth and the histogram repeated what the hidden gems scatter already showed. Their analysis tables, `volume_by_month.csv` and `score_histogram.csv`, are still produced by Phase 3 and sit unused, ready if either chart comes back.

---

## Prerequisites

- Install Tableau Public 2026.2 and sign in, since the account is required to publish.
- Confirm the eleven CSVs in `data/processed/analysis/` are present, since each sheet reads one of them.
- Keep Kriebel's Visual Vocabulary (form-to-message) and Flerlage's Chart Catalog open in a browser for reference.

---

## Color palette

| Role | Hex | Used for |
|---|---|---|
| Canvas | `#0F1B2A` | page background behind the shell |
| Panel | `#1B2A3D` | chart cards |
| Border and gridlines | `#2E4A66` | keep subtle |
| Primary | `#3DB4F2` | the main data color |
| Accent | `#E85D9E` | the one thing to notice |
| Text primary | `#E8EEF4` | labels, values |
| Text muted | `#8FA3B8` | captions |

- Heatmap diverging ramp: `#3DB4F2` at the low end through a muted middle to `#E85D9E` at the high end.
- Studio diverging ramp: below average `#E85D9E`, midpoint slate `#46617A`, above average `#3DB4F2`.
- Design rule: one message per chart, and the title states that message rather than naming the axes.
- Design rule: gridlines stay recessive, and the accent color only marks the point the viewer should catch.
- Design rule: never rely on color alone, so pair it with labels or sort order for colorblind readers.
- To enter a hex anywhere a color picker appears, click the swatch, click the **More Colors** button, and paste the hex into the field.

---

## Data connection

1. Open Tableau Public.
2. On the green **Connect** panel on the left of the start screen, click **Text file**.
3. In the file browser, select `by_year.csv` and click **Open**.
4. Look at the top menu bar and click **Data**, then **New Data Source**.
5. Choose **Text file** again and select `genre_quadrant.csv`.
6. Repeat the **Data** then **New Data Source** step for each remaining CSV the sheets below need.
7. Do not join or blend them, since each CSV is already aggregated to the grain its chart needs.

Note: older tutorials tell you to combine everything into one source. Skip that here, because separate pre-aggregated sources avoid the fan-out this project warns about.

Your **Data** pane on the left should now let you switch between the loaded data sources.

---

## Workbook defaults

1. In the top menu bar, click **Format**, then **Workbook**.
2. In the **Format Workbook** panel that opens on the left, set the default font color to `#E8EEF4`.
3. Set the default worksheet shading toward the dark palette so you are not restyling every sheet by hand.
4. Close the panel by clicking the small x at its top.

---

## Worksheets

Build one sheet per chart. To start a new sheet, click the new-worksheet icon on the tab strip along the bottom of the window. To rename a finished sheet, right-click its tab on that bottom strip and choose **Rename**.

---

### 1. KPI strip (source: `kpi_summary.csv` and `by_year.csv`)

Six headline tiles with two sparklines underneath. Build each tile as its own small sheet.

1. Start a new worksheet from the tab strip at the bottom.
2. In the **Data** pane on the left, click the `kpi_summary` data source to make it active.
3. Drag the `Metric` field from the **Data** pane to the **Filters** shelf, which sits in the upper-left area above the **Marks** card.
4. In the filter dialog that opens, check a single metric such as median score.
5. Click **OK** to close the dialog.
6. Drag the `Value` field from the **Data** pane onto the **Text** button inside the **Marks** card on the left.
7. Click the **Text** button on the **Marks** card, then click the small three-dots button in the editor.
8. Set the font size to about 28 and the style to Tableau Light, then click **OK**.
9. Click the **Color** button on the **Marks** card and set the number to text primary `#E8EEF4`.
10. Click the **Text** button again, open **Alignment**, and set both horizontal and vertical to center.
11. Repeat steps 1 through 10 for the other five tiles: most common genre, scored titles, titles analyzed, top studio, and top studio score.
12. On the titles analyzed tile only, set the **Color** to accent `#E85D9E` so one hero number carries the eye.
13. For a sparkline, start a new worksheet and click the `by_year` data source in the **Data** pane.
14. Drag the `Year` field to the **Columns** shelf along the top of the view.
15. Right-click the `Year` pill on **Columns** and choose the continuous, green version of the field.
16. Drag `Median Score` to the **Rows** shelf, just below **Columns**.
17. On the **Marks** card, open the mark-type dropdown at the top and choose **Line**.
18. In the toolbar at the top of the screen, open the fit dropdown and choose **Entire View**.
19. Right-click the vertical axis on the left and uncheck **Show Header** to hide it.
20. Right-click the horizontal axis at the bottom and uncheck **Show Header** to hide it.
21. In the top menu bar click **Format**, then **Lines**, and set gridlines and zero lines to None.
22. Click the **Color** button on the **Marks** card and set the line to primary `#3DB4F2`.
23. Repeat steps 13 through 22 for a second sparkline using `Title Count` instead of `Median Score`.

The result is a row of six numbers, with titles analyzed in pink, and two tiny axis-free lines sitting under the median score and titles analyzed tiles.

---

### 2. Score vs. Popularity by Genre (source: `genre_quadrant.csv`)

The Overview hero and the drill source into the Deep dive.

1. Start a new worksheet and click the `genre_quadrant` data source in the **Data** pane on the left.
2. Drag `Median Popularity` to the **Columns** shelf along the top of the view.
3. Right-click the `Median Popularity` pill and choose **Dimension** so it is not re-aggregated.
4. Drag `Avg Score` to the **Rows** shelf just below **Columns**.
5. Right-click the `Avg Score` pill and choose **Dimension** as well.
6. On the **Marks** card on the left, open the mark-type dropdown and choose **Circle**.
7. Drag `Genre Name` from the **Data** pane onto the **Detail** button on the **Marks** card.
8. Drag `Title Count` from the **Data** pane onto the **Size** button on the **Marks** card.
9. Click the **Analytics** tab at the top of the left pane, next to the **Data** tab.
10. Drag **Reference Line** from the **Analytics** pane onto the view and drop it on the Table area.
11. In the dialog, set the value to Median of `Avg Score` and click **OK**.
12. Drag another **Reference Line** onto the view and set it to Median of `Median Popularity`, then click **OK**.
13. Return to the **Data** tab, right-click an empty area, and choose **Create Calculated Field**.
14. Name it Underrated and enter `[Avg Score] > WINDOW_MEDIAN([Avg Score]) AND [Median Popularity] < WINDOW_MEDIAN([Median Popularity])`, then click **OK**.
15. Drag the new `Underrated` field onto the **Color** button on the **Marks** card.
16. Click **Color** on the **Marks** card, then **Edit Colors**, and set true to accent `#E85D9E` and false to a muted slate.

The result is a spread of sized bubbles split into four quadrants by two median lines, with the single loved-but-overlooked genre glowing pink just left of the vertical line.

---

### 3. Average Score by Source Material (source: `source_comparison.csv`)

Horizontal bars with the values written inside them.

1. Start a new worksheet and click the `source_comparison` data source in the **Data** pane.
2. Drag `Mean Score` to the **Columns** shelf along the top of the view.
3. Drag `Source Name` to the **Rows** shelf just below **Columns**.
4. On the **Marks** card, confirm the mark type is set to **Bar**.
5. Leave the rows in their default reverse-alphabetical order, since the labels carry the numbers and the pink bar already marks the leader.
6. Back on the **Data** tab, right-click an empty area and choose **Create Calculated Field**.
7. Name it Is Leader and enter `[Mean Score] = WINDOW_MAX([Mean Score])`, then click **OK**.
8. Drag `Is Leader` onto the **Color** button on the **Marks** card.
9. Click **Color**, then **Edit Colors**, and set true to accent `#E85D9E` and false to primary `#3DB4F2`.
10. Click **Color** again and set the bar shape to rounded if your build offers the option.
11. Drag `Mean Score` onto the **Label** button on the **Marks** card.
12. Click **Label** and set the alignment so the number sits inside the right end of each bar.
13. In the toolbar at the top, open the fit dropdown and choose **Entire View**.

The result is six rounded bars, each ending in its own score, with Light Novel at 67.2 in pink and the rest in blue.

---

### 4. Historical Score Trends (source: `by_year.csv`)

One line, no legend.

1. Start a new worksheet and click the `by_year` data source in the **Data** pane.
2. Drag `Year` to the **Columns** shelf along the top of the view.
3. Right-click the `Year` pill and choose the continuous, green version.
4. Drag `Median Score` to the **Rows** shelf just below **Columns**.
5. On the **Marks** card, open the mark-type dropdown and choose **Line**.
6. Click the **Color** button on the **Marks** card and set the line to primary `#3DB4F2`.
7. In the top menu bar click **Format**, then **Lines**, and soften the gridlines toward `#2E4A66`.
8. Right-click the vertical axis and choose **Edit Axis** to start the range at zero, which keeps the rise honest rather than dramatic.

The result is a single blue line climbing gently from 2000 to the present, shallow because the axis starts at zero.

---

### 5. Studio Performance (source: `studio_performance.csv`)

Diverging bar around the global average.

1. Start a new worksheet and click the `studio_performance` data source in the **Data** pane.
2. Drag `Delta Vs Global` to the **Columns** shelf along the top of the view.
3. Drag `Studio Name` to the **Rows** shelf just below **Columns**.
4. On the **Marks** card, confirm the mark type is **Bar**.
5. Hover over the `Studio Name` header and click the sort-descending button that appears.
6. Drag `Studio Name` from the **Data** pane onto the **Filters** shelf in the upper-left.
7. In the filter dialog, open the **Top** tab, choose By Field, Top 10 by `Delta Vs Global`, and click **OK**.
8. Add a second **Filters** entry set to Bottom 10 by `Delta Vs Global`, so both tails show and the middle drops out.
9. Drag `Delta Vs Global` onto the **Color** button on the **Marks** card.
10. Click **Color**, then **Edit Colors**, choose a diverging ramp, and set the center value to 0.
11. Set the low end to `#E85D9E`, the midpoint to `#46617A`, and the high end to `#3DB4F2`.

The result is twenty bars meeting at a zero line, ten blue reaching right from CygamesPictures down to MAPPA, and ten pink reaching left, with Kachidoki Studio the longest at about minus 17.

---

### 6. Seasonal Genre Performance (source: `genre_season.csv`)

A highlight table of genre against season.

1. Start a new worksheet and click the `genre_season` data source in the **Data** pane.
2. Drag `Season` to the **Columns** shelf along the top of the view.
3. Drag `Genre Name` to the **Rows** shelf just below **Columns**.
4. On the **Marks** card, open the mark-type dropdown and choose **Square**.
5. Drag `Avg Score` onto the **Color** button on the **Marks** card.
6. Click **Color**, then **Edit Colors**, and choose a diverging ramp running from `#3DB4F2` up to `#E85D9E`.
7. Drag `Season` on the **Columns** shelf to reorder the headers as WINTER, SPRING, SUMMER, FALL.
8. Click **Color** and add a thin border so each cell reads as its own tile.

The result is a grid of nineteen genres by four seasons, where blue cells mark the weaker genre-season pairs and pink cells mark the stronger ones, with Thriller and Mystery running pink across most of the row.

---

### 7. Hidden Gem Analysis (source: `hidden_gems.csv`)

A scatter of roughly 12,000 individual titles, the Deep dive hero.

1. Start a new worksheet and click the `hidden_gems` data source in the **Data** pane.
2. Drag `Popularity` to the **Columns** shelf along the top of the view.
3. Right-click the `Popularity` pill and choose **Dimension**.
4. Drag `Average Score` to the **Rows** shelf just below **Columns**.
5. Right-click the `Average Score` pill and choose **Dimension**.
6. On the **Marks** card, open the mark-type dropdown and choose **Circle**.
7. Drag `Anime Id` from the **Data** pane onto the **Detail** button on the **Marks** card, so each title is its own dot.
8. Click the **Color** button on the **Marks** card and drag the opacity slider down to about 40 percent.
9. Click the **Analytics** tab at the top of the left pane.
10. Drag **Reference Line** onto the view and set it to Median of `Average Score`, then click **OK**.
11. Drag another **Reference Line** onto the view and set it to Median of `Popularity`, then click **OK**.
12. Return to the **Data** tab and drag `Is Gem` onto the **Color** button on the **Marks** card.
13. Click **Color**, then **Edit Colors**, and set true to accent `#E85D9E` and false to muted `#8FA3B8`.
14. Drag `Title`, `Average Score`, and `Popularity` one at a time onto the **Tooltip** button on the **Marks** card.

The result is a dense comet-shaped cloud hugging the left axis and fanning right, split by two median lines, with the gems forming a thin pink column just left of the vertical median.

---

### 8. Median Score by Episode Count (source: `episode_bins.csv`)

A lollipop with the value in each head.

1. Start a new worksheet and click the `episode_bins` data source in the **Data** pane.
2. Drag `Episode Bin` to the **Columns** shelf along the top of the view.
3. Drag `Median Score` to the **Rows** shelf just below **Columns**.
4. Hold the Ctrl key and drag the `Median Score` pill sideways to drop a second copy onto **Rows**.
5. Click the first **Median Score** section of the **Marks** card on the left and set its mark type to **Bar**.
6. Click the second **Median Score** section of the **Marks** card and set its mark type to **Circle**.
7. Right-click the second vertical axis and choose **Dual Axis**.
8. Right-click either vertical axis and choose **Synchronize Axis**.
9. On the bar section of the **Marks** card, click **Size** and make the stem thin.
10. On the circle section of the **Marks** card, click **Size** and make the head large enough to hold a number.
11. On the circle section, drag `Median Score` onto the **Label** button and center it.
12. Set the circle color to primary `#3DB4F2` using the circle section's **Color** button.
13. Set the winning 14-26 bin to accent `#E85D9E` so the sweet spot stands out.
14. Right-click the duplicate axis and uncheck **Show Header** to hide it.
15. Right-click the vertical axis and uncheck **Show Header**, since every value is already labelled.

Note: this dual-axis bar-plus-circle is still the standard lollipop in 2026, since there is no native lollipop mark.

The result is six pale stems each capped by a labelled dot reading 60, 59, 65, 66, 63, and 64, with the 66 in pink.

---

## Overview dashboard

1. Click the new-dashboard icon on the tab strip along the bottom of the window.
2. In the **Dashboard** pane on the left, find the **Size** card and set a fixed size.
3. From the **Objects** section at the bottom of the **Dashboard** pane, hold Shift and drag a **Vertical** container onto the canvas to fill it.
4. Drag a **Text** object to the very top and type the dashboard title.
5. From the **Sheets** list on the left, drag each of the six KPI tiles into a **Horizontal** container across the top.
6. Drag the two sparkline sheets under the median score and titles analyzed tiles.
7. Drag the Score vs. Popularity by Genre sheet into the area below the KPI row as a large left-hand block.
8. Drag a **Vertical** container to the right of the quadrant.
9. Drag the Average Score by Source Material sheet into the top of that right container.
10. Drag the Historical Score Trends sheet into the bottom of that right container.
11. Confirm every object is Tiled, not Floating, so the grid holds when the window resizes.

The result is a KPI row across the top, a large quadrant filling the left, and the source bars stacked over the trend line on the right.

---

## Deep dive dashboard

1. Click the new-dashboard icon on the bottom tab strip again.
2. In the **Dashboard** pane, set the **Size** card to the same fixed size as the Overview.
3. Drag a **Horizontal** container onto the top half of the canvas.
4. Drag the Studio Performance sheet into the left side of that top container.
5. Drag the Seasonal Genre Performance sheet into the right side of that top container.
6. Drag a **Horizontal** container onto the bottom half of the canvas.
7. Drag the Hidden Gem Analysis sheet into the left side of that bottom container, taking most of the width.
8. Drag the Median Score by Episode Count sheet into the right side of that bottom container.
9. Drag the right edge of the Hidden Gem Analysis object so the scatter gets roughly two thirds of the row.

The result is a two-by-two grid: studios and the seasonal heatmap on top, the wide gems scatter and the narrow episode lollipop below.

---

## Navigation buttons

1. Open the Overview dashboard.
2. From the **Objects** section at the bottom of the **Dashboard** pane, drag a **Navigation** object to the top-right of the canvas.
3. Right-click the new button and choose **Edit Button**.
4. Set its target to the Deep dive dashboard.
5. Set the button title to Deep Dive and set the background to none so it reads as a plain tab label.
6. Click **OK** to close the dialog.
7. Add a second **Navigation** object beside it pointing at the Overview, titled Overview.
8. Style the label for the page you are on in text primary `#E8EEF4` and the other in text muted `#8FA3B8`.
9. Repeat steps 2 through 8 on the Deep dive dashboard, flipping which label is bright.

The result is a pair of tab-style labels top-right on both pages, where the current page reads bright and the other reads dim.

---

## Genre drill-through

1. Open the Overview dashboard.
2. In the top menu bar, click **Dashboard**, then **Actions**.
3. In the **Actions** dialog, click **Add Action**, then **Go to Sheet**.
4. Set the source to the Score vs. Popularity by Genre sheet and set Run action on to **Select**.
5. Set the target to the Deep dive dashboard, then click **OK**.
6. Back in the **Actions** dialog, click **Add Action**, then **Filter**.
7. Set the source to the same quadrant sheet, set Run action on to **Select**, and carry the `Genre Name` field.
8. Click **OK**, then **OK** again to close the **Actions** dialog.

Note: the filter only reaches sheets that carry a `Genre Name` field, which is the seasonal heatmap. The other Deep dive charts stay as context.

The result is that clicking a genre bubble on the Overview jumps to the Deep dive with the heatmap scoped to that genre.

---

## Dark theme and export

1. Open a dashboard, then in the top menu bar click **Dashboard**, then **Format**.
2. In the **Format Dashboard** panel on the left, set dashboard shading to Canvas `#0F1B2A`.
3. Select each sheet on the canvas and set its worksheet shading to the near-black panel tone.
4. Set the gridlines on each sheet to the border color `#2E4A66`.
5. Set fonts to text primary `#E8EEF4`, and set captions to muted `#8FA3B8`.
6. Select each object and set its outer and inner padding to about 10, with rounded card borders.
7. Confirm labels stay legible, blue and pink stay distinguishable, and the accent marks only one thing per chart.
8. In the top menu bar, click **File**, then **Export Packaged Workbook**.
9. Save the file as `tableau/anime_dashboard.twbx`, which bundles the CSVs so it opens anywhere without a re-pull.
10. To publish, click **File**, then **Save to Tableau Public As**, and sign in when prompted.

The result is a dark, self-contained workbook and a live Tableau Public link.

---

## Definition of done

- Both dashboards carry all eight charts in the right form and the dark palette.
- The navigation labels switch between tabs, and clicking a genre bubble jumps to the Deep dive scoped to that genre.
- `tableau/anime_dashboard.twbx` is saved and the viz is live on Tableau Public.
