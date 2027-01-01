"""Offline integrity checks for the hospitality benchmark and its CSV export."""

import csv
import hashlib
import json
import unittest
from itertools import product
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
STEM = ROOT / "benchmarks" / "2027-hospitality-lighting-compliance-benchmark"
PAGE = ("https://www.xiangpailighting.com/"
        "2027-global-hospitality-lighting-voltage-ada-compliance-benchmark/")

# Keep excluded names out of the public files, including these tests.
# Each key is the length in bytes of a case-folded, excluded phrase.
EXCLUDED = {
    2: {"064369b841ea15785385cdcc3b6a9564150abb1e663150cbb928e9080cf2d803"},
    6: {"e4e74805dfc97cb4b386a043ca646780de33ee73c6bae77e64b03f262fcd3d24"},
    7: {"01340e8b509b4b4d80782a11d4ef954022d6279ee51706f8262e0c66c5b65aa5"},
    8: {"63758ddeadacb989b1cc6bbe707ca9edf5150c4f7ac010d7897c8300392f36b7",
        "8a5d01e729f561740e0a6c267f5955ed6b416a8668fdfeaf0ffe81db428c7939"},
    13: {"72be2954722d384f41b531bf13f28ef5a79213240ad4283b23167bc02a0dffcd"},
    20: {"bc0f71db4433a69e74d7aefa2f6099e50a454b3b9152fe2795f5e32921acd58e"},
}


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(STEM.with_suffix(".json").read_text(encoding="utf-8"))
        cls.markets = {m["market"]: m for m in cls.data["markets"]}
        cls.zones = {z["zone"]: z for z in cls.data["zones"]}
        with STEM.with_suffix(".csv").open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream, strict=True)
            cls.columns = reader.fieldnames
            cls.rows = list(reader)

    def test_version_license_and_sources(self):
        self.assertEqual(self.data["version"], "1.1.0")
        self.assertEqual(self.data["license"], "https://opensource.org/licenses/MIT")
        self.assertEqual(self.data["url"], PAGE)
        groups = self.data["markets"] + self.data["zones"] + [self.data["factory"]]
        for group in groups:
            self.assertTrue(group["sources"])
            for source in group["sources"]:
                self.assertTrue(source["title"].strip())
                url = urlsplit(source["url"])
                self.assertEqual(url.scheme, "https")
                self.assertTrue(url.hostname)

    def test_market_coverage_and_safety_fields(self):
        supplies = {"US": (120, 60), "CA": (120, 60), "UK": (230, 50),
                    "EU": (230, 50), "AU": (230, 50)}
        self.assertEqual(len(self.data["markets"]), len(supplies))
        self.assertEqual(set(self.markets), set(supplies))
        for code, expected in supplies.items():
            with self.subTest(market=code):
                row = self.markets[code]
                self.assertEqual((row["voltage_v"], row["frequency_hz"]), expected)
                for key in ("supply", "safety", "bases", "dimming", "corridor", "wet"):
                    self.assertTrue(row[key].strip(), key)
        for label in ("307.2", "4 in", "100 mm", "27 in", "80 in"):
            self.assertIn(label, self.markets["US"]["corridor"])

    def test_zone_coverage_and_light_units(self):
        self.assertEqual(len(self.data["zones"]), 5)
        self.assertEqual(set(self.zones), {"Lobby", "Corridor", "Guestroom Bedside",
                                          "Restaurant/Bar", "Bathroom Vanity"})
        for name, zone in self.zones.items():
            with self.subTest(zone=name):
                self.assertTrue(zone["plane"].strip())
                self.assertGreater(zone["fc_min"], 0)
                self.assertLess(zone["fc_min"], zone["fc_max"])
                for side in ("min", "max"):
                    self.assertAlmostEqual(zone["lux_" + side], zone["fc_" + side] / 0.3048**2,
                                           delta=0.005)
                self.assertEqual((zone["cct_min_k"], zone["cct_max_k"]), (2700, 3000))
                self.assertGreaterEqual(zone["cri_min"], 90)

    def test_factory_ranges_and_packing_units(self):
        factory = self.data["factory"]
        self.assertEqual(factory["moq_pcs"], 5)
        for name, expected in (("sample_days", (7, 10)), ("production_days", (20, 25)),
                               ("spares_pct", (3, 5))):
            self.assertEqual((factory[name + "_min"], factory[name + "_max"]), expected)
        for metric, imperial, factor in (("cbm", "cuft", 1 / 0.3048**3),
                                         ("gross_kg", "gross_lb", 1 / 0.45359237)):
            self.assertGreater(factory[metric + "_min"], 0)
            self.assertLess(factory[metric + "_min"], factory[metric + "_max"])
            for side in ("_min", "_max"):
                self.assertAlmostEqual(factory[metric + side] * factor,
                                       factory[imperial + side], delta=0.051)

    def test_csv_is_complete_and_matches_json(self):
        pairs = [(row["market"], row["zone"]) for row in self.rows]
        self.assertCountEqual(pairs, product(self.markets, self.zones))
        self.assertEqual(len(self.columns), len(set(self.columns)))
        for row in self.rows:
            code, zone = row["market"], row["zone"]
            with self.subTest(market=code, zone=zone):
                groups = (self.markets[code], self.zones[zone], self.data["factory"])
                expected = {k: str(v) for group in groups for k, v in group.items()
                            if k != "sources"}
                self.assertEqual({k: v for k, v in row.items() if k != "source_urls"}, expected)
                for group in groups:
                    for source in group["sources"]:
                        self.assertIn(source["url"], row["source_urls"])

    def test_single_supplier_scope(self):
        for path in (STEM.with_suffix(".json"), STEM.with_suffix(".csv"),
                     STEM.parent / "README.md", ROOT / "README.md"):
            body = path.read_text(encoding="utf-8-sig").casefold().encode("utf-8")
            for size, blocked in EXCLUDED.items():
                for start in range(len(body) - size + 1):
                    if hashlib.sha256(body[start:start + size]).hexdigest() in blocked:
                        self.fail(f"Excluded phrase in {path.name} at byte {start}")


if __name__ == "__main__":
    unittest.main()
