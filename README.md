# Customer Segmentation
![Header](media/header.jpg)

# Table of Contents

[Introduction](#introduction) <br>
[Methodology](#methodology) <br>
[Requirements](#requirements) <br>
[Front-end](#front-end) <br>
[Conclusions](#conclusions) <br>
[References](#references) <br>
[About Me](#about-me)

# Introduction

While working in a company that serves goods to thousands of customers in several countries, I wanted to **create a tool** that would be useful to the sales managers in those countries by quickly showcasing **what customers to contact next**, in order to **grow sales** and **customer retention**. That is how I came to know about RFM analysis.

**RFM** is a method used for analyzing customer value. It is commonly used in database marketing and direct marketing and has received particular attention in retail and professional services industries.

This project focuses on doing RFM analysis on company sales and creating a **data visualization dashboard** showcasing **customer segmentation** that I can share with colleagues in the countries.

![Customer Segmentation Small](media/customer_segmentation_small.png)

# Methodology

Using a dataset that contains **sales orders** in a period of time, we will use **Python** to obtain the **frequency, recency** and **monetary** values in the last 365 days per customer. Later with those values we will give **R, F, and M scores** to each customer, that will allow us to cluster them in different **segments**.

# Requirements

The batch command was tested on Python 3.14.4 on Windows with the versions in [requirements.txt](requirements.txt). From the repository root in PowerShell, create a virtual environment and install the batch dependencies:

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe code/rfm.py
```

The command reads `data/sales_asia.csv` and regenerates `output/rfm_asia.csv`. Both default paths are resolved from the repository, so the command can also run from another directory when invoked by its full path. Use `--input` and `--output` to select other files. Relative override paths are resolved from the current directory.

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

The front-end of this project consists in a **Power BI dashboard** that processes the CSV resulting from executing the previous Python code, and visualizes the results in a pleasing dashboard. That dashboard then can be shared with multiple colleagues in the different countries of the company. You can access that file [here](output/customer_segmentation.pbix) for exploring it.

![Customer Segmentation](media/customer_segmentation.png)

![RFM Analysis](media/rfm_analysis.png)

We observe that a lot of our customers (32 %) are **lost** or **hibernating** (they have a few orders from long ago). However, 28 % of our customers are either **champions** or **loyal customers**, meaning they spend the most and frequently. A segment to take care is **can't lose**, second segment with highest revenue, comprised of customers who used to spend a lot but have not returned in a while.

### Refresh the report from a new checkout

1. Open [customer_segmentation.pbix](output/customer_segmentation.pbix) in Power BI Desktop and select **Transform data**.
2. Under **Manage Parameters**, create a required **Text** parameter named `RfmCsvPath`. Set its current value to the full path of `output/rfm_asia.csv` in your checkout. The batch command and notebook both write to this file by default.
3. Select the existing `rfm` query, open **Advanced Editor**, and replace its contents with [rfm.pq](output/rfm.pq). The Power Query reads the 11-column UTF-8 export and keeps customer IDs as text.
4. Select **Close & Apply**, then **Refresh**. With the checked-in CSV, confirm the `rfm` table loads 16,569 rows and the country and segment visuals populate. Save the report. When opening that saved report from another checkout, update `RfmCsvPath` to the new CSV location.

The replacement query is tracked as source. The bundled PBIX requires the one-time edit above.

### User Manual

We can share the dashboard with our country sales managers so they can be **guided to the customer id's on the different segments** and **take specific actions on them**. Let's view an example: my Chinese colleague needs to be guided on what customers to contact next to **improve customer retention** or to **increase sales**. They would just need to open this dashboard, click on country (top right) and then on customer segment **need attention** or **at risk**, to have a specific list of customers, ordered by revenue spent in the last 365 days. (An unedited dataset would also include customer names and contact details, which in this case have been omitted for privacy reasons).

![Country - Need Attention](media/cs_cn_need_attention.png)

![Country - At Risk](media/cs_cn_at_risk.png)

A **reference guide** to the 11 segments and suggested actions per segment is included in the last tab of the dashboard.

![Reference](media/reference.png)

# Conclusions

**Customer segmentation** with the **RFM** methodology in sales is an effective way to help employees to focus their efforts by **targeting customers on a priority basis** and taking different actions on them. This kind of project **flexible** as the number of segments can be adapted to the business needs, and the period of time in the analysis can be extended or reduced as well. The use of Power BI to **share** the dashboard to colleagues in an enterprise environment as a web app is very convenient for companies already working in the Microsoft ecosystem.

# References

[**Guillaume Martin** - RFM Segmentation with Python](https://guillaume-martin.github.io/rfm-segmentation-with-python.html)

[**Google Cloud** - Predicting Customer Lifetime Value with AI Platform](https://cloud.google.com/architecture/clv-prediction-with-offline-training-intro#overview)

