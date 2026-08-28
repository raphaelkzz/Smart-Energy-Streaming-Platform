import csv
import sys
import tempfile
import unittest
from pathlib import Path


PRODUCER_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PRODUCER_DIR))

from prepare_uci_subset import read_tail, select_meters, write_long_csv


class PrepareUciSubsetTests(unittest.TestCase):
    def test_tail_selection_and_long_output(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "uci.txt"
            source.write_text(
                '"";"MT_001";"MT_002";"MT_003"\n'
                '"2020-01-01 00:00:00";1,0;9,0;0\n'
                '"2020-01-01 00:15:00";2,0;9,0;3,0\n'
                '"2020-01-01 00:30:00";3,0;9,0;4,0\n',
                encoding="utf-8",
            )
            header, rows = read_tail(source, 2)
            indexes = select_meters(header, rows, 1, 8.0, 1.0)
            self.assertEqual(["MT_003"], [header[index] for index in indexes])

            output = root / "long.csv"
            self.assertEqual(2, write_long_csv(output, header, rows, indexes))
            with output.open(encoding="utf-8", newline="") as handle:
                records = list(csv.DictReader(handle))
            self.assertEqual("2020-01-01 00:15:00", records[0]["event_time"])
            self.assertEqual("3.000000", records[0]["power_kw"])


if __name__ == "__main__":
    unittest.main()
