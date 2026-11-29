"""Generate the customer segmentation CSV used by Power BI."""

import argparse
import json
import warnings
from datetime import date
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_ROOT / "data" / "sales_asia.csv"
DEFAULT_OUTPUT = PROJECT_ROOT / "output" / "rfm_asia.csv"
LOOKBACK_DAYS = 365
SCORE_QUANTILES = (0.2, 0.4, 0.6, 0.8)
SALES_COLUMNS = {"country", "id", "week.year", "revenue", "units"}
# Each row is a recency score. Entries run from combined score 1 through 5.
SEGMENTS = {
    1: ("lost", "lost", "at risk", "at risk", "can't lose"),
    2: ("lost", "hibernating", "at risk", "at risk", "at risk"),
    3: ("about to sleep", "about to sleep", "need attention", "loyal customers", "loyal customers"),
    4: ("promising", "potential loyalists", "potential loyalists", "loyal customers", "loyal customers"),
    5: ("new customers", "potential loyalists", "potential loyalists", "loyal customers", "champions"),
}


def load_sales(input_path: Path) -> pd.DataFrame:
    """Read sales and convert each year-week value to its Monday."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", pd.errors.ParserWarning)
            sales = pd.read_csv(input_path, sep=";", dtype=str, keep_default_na=False, index_col=False)
    except pd.errors.EmptyDataError as exc:
        raise ValueError("Sales CSV is empty.") from exc
    except pd.errors.ParserWarning as exc:
        raise ValueError("Sales CSV contains a row with unexpected fields.") from exc
    missing = SALES_COLUMNS.difference(sales.columns)
    if missing:
        raise ValueError(f"Missing sales columns: {', '.join(sorted(missing))}.")
    if sales.empty:
        raise ValueError("Sales CSV contains no orders.")

    for column, pattern in (("country", r"[A-Z]{2}"), ("id", r"[A-Za-z0-9][A-Za-z0-9_.-]*")):
        sales[column] = sales[column].str.strip()
        if not sales[column].str.fullmatch(pattern).fillna(False).all():
            raise ValueError(f"Invalid {column} in sales CSV.")

    for column, pattern in (("revenue", r"[+-]?[0-9]+(?:,[0-9]+)?"), ("units", r"[+-]?[0-9]+")):
        values = sales[column].str.strip()
        if not values.str.fullmatch(pattern).fillna(False).all():
            raise ValueError(f"Invalid {column} in sales CSV.")
        sales[column] = pd.to_numeric(values.str.replace(",", ".", regex=False))

    parts = sales["week.year"].str.strip().str.extract(r"^([0-9]{1,2})\.([0-9]{4})$")
    week = parts[0].str.zfill(2)
    year = parts[1]
    week_key = year + week
    dates = pd.to_datetime(week_key + "-1", format="%Y%W-%w", errors="coerce")
    if not (week.between("01", "53") & dates.dt.strftime("%Y%W").eq(week_key)).fillna(False).all():
        raise ValueError("Invalid week.year in sales CSV. Use a valid Monday-based week (01–53) and year.")
    sales["date"] = dates
    return sales.drop(columns="week.year").rename(columns={"revenue": "monetary"})


def scoring_window(sales: pd.DataFrame, as_of: date | None) -> tuple[pd.Timestamp, pd.Timestamp]:
    if sales.empty:
        raise ValueError("Sales data contains no orders.")
    cutoff = pd.Timestamp(as_of) if as_of is not None else sales["date"].max() + pd.Timedelta(days=1)
    return cutoff - pd.Timedelta(days=LOOKBACK_DAYS), cutoff


def segment_customers(sales: pd.DataFrame, *, as_of: date | None = None) -> pd.DataFrame:
    """Aggregate and score customer-country pairs in the selected sales window."""
    start, cutoff = scoring_window(sales, as_of)
    orders = sales.loc[sales["date"].between(start, cutoff, inclusive="left")].copy()
    if orders.empty:
        raise ValueError("No orders fall within the scoring window.")
    orders["days_since_purchase"] = (cutoff - orders["date"]).dt.days
    rfm = orders.groupby(["country", "id"], as_index=False).agg(
        recency=("days_since_purchase", "min"),
        frequency=("date", "size"),
        monetary=("monetary", "sum"),
    )
    rfm = rfm[["id", "country", "recency", "frequency", "monetary"]]
    ids = rfm["id"]
    if ids.str.fullmatch(r"[0-9]+").all():
        # Keep numeric ordering for the historical file without converting IDs to numbers.
        rfm = rfm.assign(id_sort=ids.str.zfill(int(ids.str.len().max())))
        rfm = rfm.sort_values(["id_sort", "id", "country"], ignore_index=True).drop(columns="id_sort")
    else:
        rfm = rfm.sort_values(["id", "country"], ignore_index=True)

    for metric, score in (("recency", "r"), ("frequency", "f"), ("monetary", "m")):
        values = rfm[metric]
        thresholds = values.quantile(SCORE_QUANTILES)
        rank = 1 + sum(values.gt(threshold).astype(int) for threshold in thresholds)
        rfm[score] = 6 - rank if metric == "recency" else rank

    rfm["rfm_score"] = rfm["r"].astype(str) + rfm["f"].astype(str) + rfm["m"].astype(str)
    rfm["fm"] = (rfm["f"] + rfm["m"]) // 2
    rfm["segment"] = [SEGMENTS[r][fm - 1] for r, fm in zip(rfm["r"], rfm["fm"], strict=True)]
    return rfm


def write_rfm(rfm: pd.DataFrame, output_path: Path) -> None:
    """Write the 11-column UTF-8 report input."""
    rfm.to_csv(output_path, encoding="utf-8", index=False, float_format="%.2f")


def metadata_path(output_path: Path) -> Path:
    return output_path.with_name(output_path.name + ".metadata.json")


def write_report_metadata(sales: pd.DataFrame, output_path: Path, *, as_of: date | None = None) -> None:
    """Record the source week and date boundaries separately from the report refresh time."""
    start, cutoff = scoring_window(sales, as_of)
    latest_week = sales.loc[sales["date"].between(start, cutoff, inclusive="left"), "date"].max()
    metadata = {
        "latest_sales_week": latest_week.date().isoformat(),
        "window_start": start.date().isoformat(),
        "window_cutoff_exclusive": cutoff.date().isoformat(),
    }
    metadata_path(output_path).write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Sales CSV path")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="RFM CSV path")
    parser.add_argument("--as-of", type=date.fromisoformat, help="Exclusive scoring cutoff (YYYY-MM-DD)")
    args = parser.parse_args()

    if args.input.resolve() in {args.output.resolve(), metadata_path(args.output).resolve()}:
        parser.error("The input must differ from the CSV and metadata output paths.")

    try:
        sales = load_sales(args.input)
        rfm = segment_customers(sales, as_of=args.as_of)
        write_rfm(rfm, args.output)
        write_report_metadata(sales, args.output, as_of=args.as_of)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Could not generate the RFM CSV: {exc}\n")

    print(f"Wrote {len(rfm):,} customer-country profiles to {args.output}")


if __name__ == "__main__":
    main()
