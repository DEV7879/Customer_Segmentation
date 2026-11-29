# Customer Segmentation

Use recency, frequency, and monetary value to identify customer-country profiles for outreach. The **synthetic demo** includes 240 generated profiles across three markets and uses the same scoring code as the historical analysis. [Open the synthetic Power BI demo](output/demo/customer_segmentation_demo.pbix)

# Table of Contents

[Introduction](#introduction) <br>
[Methodology](#methodology) <br>
[Requirements](#requirements) <br>
[Front-end](#front-end) <br>
[Conclusions](#conclusions) <br>
[References](#references) <br>
[Sharing review](#sharing-review)

# Introduction

Sales teams can use RFM scoring to prioritize customers based on when they last ordered, how often they ordered, and their net spending. This project adapts the original customer segmentation analysis by Daniel Isidro into a reproducible Python pipeline and a Power BI outreach report. [Original project](https://github.com/daniel-isidro/customer_segmentation)

# Methodology

Using a dataset that contains **sales orders** in a period of time, we will use **Python** to obtain the **frequency, recency** and **monetary** values in the last 365 days per customer. Later with those values we will give **R, F, and M scores** to each customer, that will allow us to cluster them in different **segments**.

# Requirements

The batch command was tested on Python 3.14.4 on Windows with the versions in [requirements.txt](requirements.txt). From the repository root in PowerShell, create a virtual environment and install the batch dependencies:

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe code/rfm.py
```

The command reads `data/sales_asia.csv` and regenerates `output/rfm_asia.csv` and its companion file, `rfm_asia.csv.metadata.json`. Default paths are resolved from the repository, so the command can also run from another directory when invoked by its full path. Use `--input` and `--output` to select other files. Relative override paths are resolved from the current directory.

```powershell
.venv\Scripts\python.exe code/rfm.py --input data/sales_asia.csv --output output/rfm_preview.csv
```

The [notebook](code/customer_segmentation_asia.ipynb) calls the same Python module. Open it in Jupyter with a kernel using the batch environment and start Jupyter from the repository root or `code/`. Matplotlib is optional for the notebook charts. The batch command requires neither Jupyter nor Matplotlib.

Run the regression tests with `.venv\Scripts\python.exe -m unittest discover -s tests -v`.

## Sales input and scoring rules

- The input uses semicolons and requires `country`, `id`, `week.year`, `revenue`, and `units`. Use two uppercase letters for country and an ID that starts with a letter or digit and contains only ASCII letters, digits, periods, underscores, or hyphens. IDs stay as text, so `001` and `1` identify different customers. Revenue uses a comma decimal separator and units are signed whole numbers.
- `week.year` uses Monday-based calendar weeks (`%W`), with week 1 beginning on the first Monday of the year. Week 53 is accepted only when its Monday falls in that year. The cutoff defaults to the day after the latest parsed sales week. Use `--as-of YYYY-MM-DD` for historical runs. The scoring window includes the day 365 days before the cutoff and excludes the cutoff itself.
- Each row counts as one order because the source has no order ID. Identical-looking rows are counted separately. Negative-revenue rows reduce net spend and also count toward order frequency and recency, preserving the published results. With a reliable transaction-type field, review whether returns should contribute to purchase activity.
- The output includes customer-country pairs with activity in the window. The **lost** segment contains low-scoring profiles within that population. Customers with no in-window rows are absent. A win-back list for those customers needs a historical customer list and an explicit inactivity rule.
- Quintiles are calculated across all customer-country pairs. Equal metric values receive equal scores, which can leave score buckets uneven. The combined frequency and monetary score rounds down before the segment lookup. Verify that revenue is in a common currency before using global monetary comparisons across markets.

# Front-end

The **Customer Segmentation** page shows profile counts, each segment's share of profiles in the selected market, net revenue, and a customer outreach list. The **RFM analysis** page compares segments using median days since last order, average orders per profile, and median net revenue per profile. Revenue is shown in source units because the input has no currency field. Both pages show the latest included sales week, scoring window, and the separate UTC model refresh time.

### Refresh the report from a new checkout

1. Open the synthetic demo or the [historical report](output/customer_segmentation.pbix) in Power BI Desktop and select **Transform data**.
2. Under **Manage Parameters**, select `RfmCsvPath` and set **Current Value** to the full path of the matching CSV. Use `output/demo/rfm_demo.csv` for the demo and `output/rfm_asia.csv` for the historical report. Keep the matching `.metadata.json` file beside the CSV so the sales dates populate.
3. Select **Close & Apply**, then **Refresh**. Confirm that the `rfm` table contains 240 rows for the demo or 16,569 rows for the historical report. Save the report to retain your local path.

The bundled reports contain the parameterized queries for [customer profiles](output/rfm.pq) and [freshness metadata](output/report_metadata.pq). If the companion file is unavailable, the sales date fields are blank and the refresh time still appears. Regenerate the synthetic inputs with `.venv\Scripts\python.exe code/build_demo.py`.

### User Manual

In the synthetic demo, choose **JP** for Country and **at risk** for Segment. The outreach list shows 13 synthetic profiles in descending order of net revenue. Open **RFM analysis** to see how recently and frequently those profiles ordered. The slicers carry over to that page. The historical report also includes a **Reference** page with segment definitions.

## Sharing review

- Use the files in [output/demo](output/demo/) for portfolio examples. The demo starts from generated orders, uses IDs prefixed with `DEMO-`, and imports only the synthetic CSV. Capture any new portfolio screenshots from the demo.
- The historical sales CSV, RFM CSV, PBIX, and legacy screenshots contain customer-level identifiers or financial figures. The upstream project mentions removing names and contact details, but the source repository did not identify a license or confirm redistribution rights. These historical artifacts and the repository are already public. Confirm clearance with the data owner before further sharing. If clearance is unavailable, ask the repository owner to restrict access and address existing copies and Git history. [Upstream project](https://github.com/daniel-isidro/customer_segmentation)
- Visual export is disabled in the reports. A downloaded historical PBIX still contains the full imported model. For sharing by country, use a restricted Power BI workspace, assign users to tested row-level security roles as Viewers, and review Build, download, and export permissions with the workspace owner. Test using a Viewer account for each market before distributing real data. This repository does not assign organizational users or configure a Power BI service workspace. [Microsoft Power BI row-level security](https://learn.microsoft.com/en-us/fabric/security/service-admin-row-level-security)

# Conclusions

RFM gives sales teams a repeatable way to prioritize outreach. The workflow combines a tested scoring pipeline with a report that lets users inspect profiles by market and segment.

# References

[**Guillaume Martin** - RFM Segmentation with Python](https://guillaume-martin.github.io/rfm-segmentation-with-python.html)

[**Google Cloud** - Predicting Customer Lifetime Value with AI Platform](https://cloud.google.com/architecture/clv-prediction-with-offline-training-intro#overview)

