# 2027 Global Hospitality Lighting Engineering Benchmark

Xiangpai Lighting publishes this [open engineering reference](https://www.xiangpailighting.com/2027-global-hospitality-lighting-voltage-ada-compliance-benchmark/) alongside its [architectural tear sheets and model JSON](https://www.xiangpailighting.com/spec-sheets/). Version **1.1.0**, dated 2027-01-01, covers five destinations and five hotel tasks. The [MIT license](../LICENSE) covers the original compilation. Linked standards and third-party publications retain their own terms. Keep the license notice when redistributing the data.

## Choose a format

- [JSON](2027-hospitality-lighting-compliance-benchmark.json) stores metadata, five records in `markets`, five in `zones` and one shared `factory` object. Each group includes an array of `sources` with titles and URLs.
- [CSV](2027-hospitality-lighting-compliance-benchmark.csv) is a UTF-8 file with a header and 25 records. The unique key is `(market, zone)`. Each row joins that destination to one task and repeats the same factory assumptions. Read `source_urls` by splitting on ` | `. Use a CSV parser to preserve quoted commas. Avoid summing repeated factory quantities.

## Data dictionary

| Field family | Units and interpretation |
|---|---|
| `market`, `voltage_v`, `frequency_hz`, `supply` | US, CA, UK, EU or AU. Nominal single-phase AC volts and hertz. Check the actual branch, including commercial exceptions. |
| `safety`, `bases`, `dimming` | Evidence to request, example replaceable lamp bases and control interfaces to verify. A socket does not determine voltage or driver compatibility. |
| `corridor`, `wet` | Accessible path review in inches and millimetres where applicable, plus local exposure and location checks. For US wall fixtures, 4 in equals 101.6 mm. The ADA text prints 100 mm. A 102 mm projection exceeds 4 in. |
| `zone`, `plane`, `notes` | Hotel task, measurement plane and mock-up checks. The same task examples apply across markets. |
| `fc_min/max`, `lux_min/max` | Illuminance range on the stated plane. Multiply footcandles by 1 / 0.3048² for lux, then round to two decimals. |
| `cct_min_k`, `cct_max_k`, `cri_min` | Suggested colour temperature in kelvin and minimum general colour rendering index. |
| `moq_pcs`, `moq_terms`, `sample_days_*`, `production_days_*`, `timing_basis` | Mixed-order starting quantity in pieces, separate sample and production windows in days, subject to written acceptance. |
| `spares_pct_*`, `spares_basis` | Planning percentage by interchangeable part number. Round up once per part. Confirm driver quantities separately. |
| `outer_mm_*`, `outer_in_*`, `cbm_*`, `cuft_*`, `gross_kg_*`, `gross_lb_*` | Outer length × width × height, cubic metres and cubic feet, gross kilograms and pounds per example crate. The suffixes `_min` and `_max` identify the smaller and larger worked cases. |
| `packing_basis`, `packing_inputs`, `packing_formula` | Transport envelopes, net mass, protection and tare assumptions for the two offline calculator examples. |

## Read a schedule row

Run from the repository root with Python 3.9 or later.

```python
import csv
from pathlib import Path

path = Path("benchmarks/2027-hospitality-lighting-compliance-benchmark.csv")
with path.open(encoding="utf-8", newline="") as stream:
    row = next(r for r in csv.DictReader(stream)
               if (r["market"], r["zone"]) == ("US", "Corridor"))
print(row["supply"], row["plane"], row["lux_min"], row["lux_max"])
```

The illuminance bands follow historical IESNA categories in the linked ConTech guide. The chosen task planes, 2700–3000 K palette and CRI ≥90 are project examples. Do not use them as mandatory lighting levels or as a substitute for a current lighting design, emergency review or site test.

Reproduce the crate examples with [the offline calculator](../skills/hospitality-lighting-spec/SKILL.md). Use `boq-cbm --unit cm --quantity 1` with `--type sconce --length 35 --width 18 --height 12 --net-kg 3` or `--type chandelier --length 80 --width 80 --height 60 --net-kg 22`. Replace both estimates with approved packing dimensions and a measured gross mass before freight booking.

Check the jurisdiction, mounting, lamp or driver, exact safety evidence, local wet-zone rules and written factory terms for every model. A planning row cannot certify a fitting.
