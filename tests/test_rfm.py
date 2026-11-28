import csv
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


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

    def test_custom_paths_keep_customer_country_pairs_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            (directory / "orders.csv").write_text(
                "country;id;week.year;revenue;units\n"
                "KR;7;1.2020;100,00;1\n"
                "KR;7;2.2020;-10,00;-1\n"
                "JP;7;1.2020;40,00;1\n",
                encoding="utf-8",
            )
            subprocess.run(
                [sys.executable, str(ROOT / "code/rfm.py"), "--input", "orders.csv", "--output", "profiles.csv"],
                cwd=directory,
                check=True,
            )
            _, *rows = read_profiles(directory / "profiles.csv")
            self.assertEqual([row[:5] for row in rows], [
                ["7", "JP", "8", "1", "40.00"],
                ["7", "KR", "1", "2", "90.00"],
            ])


if __name__ == "__main__":
    unittest.main()
