"""Generate the customer segmentation CSV used by Power BI."""

import argparse
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "sales_asia.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "output" / "rfm_asia.csv"
LOOKBACK_DAYS = 365
SCORE_QUANTILES = (0.2, 0.4, 0.6, 0.8)
SEGMENT_MAP = {
    r"22": "hibernating",
    r"[1-2][1-2]": "lost",
    r"15": "can't lose",
    r"[1-2][3-5]": "at risk",
    r"3[1-2]": "about to sleep",
    r"33": "need attention",
    r"55": "champions",
    r"[3-5][4-5]": "loyal customers",
    r"41": "promising",
    r"51": "new customers",
    r"[4-5][2-3]": "potential loyalists",
}


def load_sales(input_path: Path) -> pd.DataFrame:
    """Read sales and convert each year-week value to its Monday."""
    sales = pd.read_csv(input_path, sep=";", decimal=",", dtype={"week.year": str})
    parts = sales["week.year"].str.split(".", expand=True)
    sales["date"] = pd.to_datetime(parts[1] + parts[0] + "-1", format="%Y%W-%w")
    return sales.drop(columns="week.year").rename(columns={"revenue": "monetary"})


def segment_customers(sales: pd.DataFrame) -> pd.DataFrame:
    """Aggregate and score customer-country pairs in the latest sales window."""
    as_of = sales["date"].max() + pd.Timedelta(days=1)
    start = as_of - pd.Timedelta(days=LOOKBACK_DAYS)
    orders = sales.loc[sales["date"].ge(start)].copy()
    orders["days_since_purchase"] = (as_of - orders["date"]).dt.days
    rfm = orders.groupby(["country", "id"], as_index=False).agg(
        recency=("days_since_purchase", "min"),
        frequency=("date", "size"),
        monetary=("monetary", "sum"),
    )
    rfm = rfm[["id", "country", "recency", "frequency", "monetary"]]
    rfm = rfm.sort_values(["id", "country"], ignore_index=True)

    for metric, score in (("recency", "r"), ("frequency", "f"), ("monetary", "m")):
        values = rfm[metric]
        thresholds = values.quantile(SCORE_QUANTILES)
        rank = 1 + sum(values.gt(threshold).astype(int) for threshold in thresholds)
        rfm[score] = 6 - rank if metric == "recency" else rank

    rfm["rfm_score"] = rfm["r"].astype(str) + rfm["f"].astype(str) + rfm["m"].astype(str)
    rfm["fm"] = (rfm["f"] + rfm["m"]) // 2
    segment_code = rfm["r"].astype(str) + rfm["fm"].astype(str)
    rfm["segment"] = segment_code.replace(SEGMENT_MAP, regex=True)
    return rfm


def write_rfm(rfm: pd.DataFrame, output_path: Path) -> None:
    """Write the 11-column UTF-8 report input."""
    rfm.to_csv(output_path, encoding="utf-8", index=False, float_format="%.2f")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Sales CSV path")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="RFM CSV path")
    args = parser.parse_args()

    if args.input.resolve() == args.output.resolve():
        parser.error("Input and output must be different files.")

    try:
        rfm = segment_customers(load_sales(args.input))
        write_rfm(rfm, args.output)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Could not generate the RFM CSV: {exc}\n")

    print(f"Wrote {len(rfm):,} customer-country profiles to {args.output}")


if __name__ == "__main__":
    main()
