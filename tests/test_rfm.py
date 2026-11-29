import csv
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

import pandas as pd


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from build_demo import build_demo
from rfm import SEGMENTS, load_sales, segment_customers

ROOT = Path(__file__).resolve().parents[1]
HEADER = "country;id;week.year;revenue;units\n"


def read_profiles(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as csv_file:
        return list(csv.reader(csv_file))


class RfmCommandTests(unittest.TestCase):
    def test_default_paths_and_baseline_from_another_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            outside = Path(temp)
            checkout = outside / "checkout"
            for directory in ("code", "data", "output"):
                (checkout / directory).mkdir(parents=True)
            for source in ("code/rfm.py", "data/sales_asia.csv"):
                shutil.copyfile(ROOT / source, checkout / source)

            subprocess.run([sys.executable, str(checkout / "code/rfm.py")], cwd=outside, check=True)
            self.assertEqual(
                read_profiles(checkout / "output/rfm_asia.csv"),
                read_profiles(ROOT / "output/rfm_asia.csv"),
            )
            metadata = checkout / "output/rfm_asia.csv.metadata.json"
            self.assertEqual(
                json.loads(metadata.read_text(encoding="utf-8")),
                json.loads((ROOT / "output/rfm_asia.csv.metadata.json").read_text(encoding="utf-8")),
            )

    def test_custom_paths_keep_customer_country_pairs_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "orders.csv").write_text(
                HEADER
                + "KR;007;1.2020;100,00;1\n"
                + "KR;007;2.2020;-10,00;-1\n"
                + "JP;007;1.2020;40,00;1\n"
                + "JP;007;3.2020;999,00;1\n",
                encoding="utf-8",
            )
            subprocess.run(
                [
                    sys.executable, str(ROOT / "code/rfm.py"),
                    "--input", "orders.csv", "--output", "profiles.csv", "--as-of", "2020-01-14",
                ],
                cwd=directory,
                check=True,
            )
            _, *rows = read_profiles(directory / "profiles.csv")
            self.assertEqual([row[:5] for row in rows], [
                ["007", "JP", "8", "1", "40.00"],
                ["007", "KR", "1", "2", "90.00"],
            ])
            metadata = json.loads((directory / "profiles.csv.metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata, {
                "latest_sales_week": "2020-01-13",
                "window_start": "2019-01-14",
                "window_cutoff_exclusive": "2020-01-14",
            })


class SyntheticDemoTests(unittest.TestCase):
    def test_demo_regenerates_without_historical_ids(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "rfm_demo.csv"
            build_demo(output)
            profiles = read_profiles(output)
            self.assertEqual(profiles, read_profiles(ROOT / "output/demo/rfm_demo.csv"))
            self.assertEqual(len(profiles) - 1, 240)
            self.assertTrue(all(row[0].startswith("DEMO-") for row in profiles[1:]))
            metadata = output.with_name(output.name + ".metadata.json")
            expected = ROOT / "output/demo/rfm_demo.csv.metadata.json"
            self.assertEqual(metadata.read_text(encoding="utf-8"), expected.read_text(encoding="utf-8"))


class SalesValidationTests(unittest.TestCase):
    def test_rejects_invalid_input(self):
        cases = [
            ("", "Sales CSV is empty"),
            (HEADER, "contains no orders"),
            ("country;id\nKR;7\n", "Missing sales columns"),
            (HEADER + "KR; ;01.2020;20,50;2\n", "Invalid id"),
            (HEADER + "KR;=7;01.2020;20,50;2\n", "Invalid id"),
            (HEADER + ";7;01.2020;20,50;2\n", "Invalid country"),
            (HEADER + "KR;7;53.2019;20,50;2\n", "Invalid week.year"),
            (HEADER + "KR;7;00.2020;20,50;2\n", "Invalid week.year"),
            (HEADER + "KR;7;nonsense;20,50;2\n", "Invalid week.year"),
            (HEADER + "KR;7;01.2020;inf;2\n", "Invalid revenue"),
            (HEADER + "KR;7;01.2020;20,50;1,5\n", "Invalid units"),
            (HEADER + "KR;7;01.2020;20,50;2;extra\n", "unexpected fields"),
        ]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sales.csv"
            for contents, expected in cases:
                with self.subTest(contents=contents):
                    path.write_text(contents, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, expected):
                        load_sales(path)

    def test_valid_week_53_and_country_code_na(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sales.csv"
            path.write_text(HEADER + "NA;001;53.2024;20,50;2\nNA;1;01.2025;1,00;1\n", encoding="utf-8")
            sales = load_sales(path)
        self.assertEqual(list(sales["country"]), ["NA", "NA"])
        self.assertEqual(list(sales["date"].dt.date), [date(2024, 12, 30), date(2025, 1, 6)])
        self.assertEqual(set(segment_customers(sales)["id"]), {"001", "1"})


class ScoringTests(unittest.TestCase):
    def test_window_includes_start_and_excludes_cutoff(self):
        sales = pd.DataFrame({
            "country": ["JP"] * 4,
            "id": ["before", "first", "last", "cutoff"],
            "date": pd.to_datetime(["2020-12-31", "2021-01-01", "2021-12-31", "2022-01-01"]),
            "monetary": [1, 2, 3, 4],
        })
        rfm = segment_customers(sales, as_of=date(2022, 1, 1))
        self.assertEqual(dict(zip(rfm["id"], rfm["recency"])), {"first": 365, "last": 1})
        with self.assertRaisesRegex(ValueError, "No orders fall within"):
            segment_customers(sales, as_of=date(2020, 1, 1))

    def test_equal_values_keep_equal_scores_across_countries(self):
        sales = pd.DataFrame({
            "country": ["JP", "KR"],
            "id": ["7", "7"],
            "date": pd.to_datetime(["2020-01-06", "2020-01-06"]),
            "monetary": [50, 50],
        })
        rfm = segment_customers(sales)
        self.assertEqual(list(rfm["rfm_score"]), ["511", "511"])
        self.assertEqual(list(rfm["segment"]), ["new customers", "new customers"])

    def test_all_score_pairs_preserve_legacy_mapping(self):
        legacy_rules = {
            "22": "hibernating",
            "[1-2][1-2]": "lost",
            "15": "can't lose",
            "[1-2][3-5]": "at risk",
            "3[1-2]": "about to sleep",
            "33": "need attention",
            "55": "champions",
            "[3-5][4-5]": "loyal customers",
            "41": "promising",
            "51": "new customers",
            "[4-5][2-3]": "potential loyalists",
        }
        pairs = [(r, fm) for r in range(1, 6) for fm in range(1, 6)]
        legacy = pd.Series([f"{r}{fm}" for r, fm in pairs]).replace(legacy_rules, regex=True)
        self.assertEqual([SEGMENTS[r][fm - 1] for r, fm in pairs], list(legacy))


if __name__ == "__main__":
    unittest.main()
