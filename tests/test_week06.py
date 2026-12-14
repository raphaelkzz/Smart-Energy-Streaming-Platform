import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from measure_week06 import memory_bytes, percentile


class Week06MetricTests(unittest.TestCase):
    def test_docker_memory_units(self):
        self.assertEqual(memory_bytes("1.5GiB / 8GiB"), 1610612736)
        self.assertEqual(memory_bytes("256MiB / 8GiB"), 268435456)

    def test_nearest_rank_percentile(self):
        values = [1, 2, 3, 4, 5]
        self.assertEqual(percentile(values, .5), 3)
        self.assertEqual(percentile(values, .95), 5)


if __name__ == "__main__":
    unittest.main()
