"""Generate independent synthetic inputs for the portfolio report."""

from pathlib import Path
from random import Random

import pandas as pd

from rfm import PROJECT_ROOT, segment_customers, write_report_metadata, write_rfm


def build_demo(output_path: Path) -> None:
    generator = Random(731)
    rows = []
    first_week = pd.Timestamp("2025-01-06")
    for country in ("AU", "JP", "SG"):
        for number in range(1, 81):
            customer_id = f"DEMO-{number:03}"
            last_week = generator.randrange(52)
            order_count = generator.randrange(1, 17)
            for order in range(order_count):
                week = last_week if order == 0 else generator.randrange(last_week + 1)
                amount = generator.randint(10, 1200) * generator.choice((1, 2, 4))
                rows.append((country, customer_id, first_week + pd.Timedelta(weeks=week), amount))

    sales = pd.DataFrame(rows, columns=["country", "id", "date", "monetary"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    write_rfm(segment_customers(sales), output_path)
    write_report_metadata(sales, output_path)


if __name__ == "__main__":
    build_demo(PROJECT_ROOT / "output" / "demo" / "rfm_demo.csv")
