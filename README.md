# Hospitality lighting spec

An MIT-licensed Agent Skill and offline calculator for architects, interior designers, lighting and MEP engineers, and developers building fixture schedules. Python 3.9+ is sufficient for every calculation. No model, account or network connection is required to run the CLI.

## Open Hospitality Lighting Datasets (v1.2.0)

Use the [data dictionary and examples](datasets/README.md) to build a fixture shortlist and a separate checklist for the destination market. The catalog covers nine categories and includes model identifiers, dimensions in millimetres, engineering options and source documents. The market table covers US, CA, UK, EU, AU, GCC, SG and JP. It pairs local voltage and frequency profiles with accessibility checks and links to the relevant authorities.

| Dataset | Records | Fields | Download |
|---|---:|---:|---|
| Hospitality lighting checks by market | 8 | 17 | [CSV](https://raw.githubusercontent.com/shijie617/hospitality-lighting-spec-skill/main/datasets/xiangpai_global_hospitality_lighting_standards_2027.csv) · [JSONL](https://raw.githubusercontent.com/shijie617/hospitality-lighting-spec-skill/main/datasets/xiangpai_global_hospitality_lighting_standards_2027.jsonl) |
| Architectural fixture catalog | 70 | 44 | [CSV](https://raw.githubusercontent.com/shijie617/hospitality-lighting-spec-skill/main/datasets/xiangpai_architectural_spec_catalog_70_2027.csv) · [JSONL](https://raw.githubusercontent.com/shijie617/hospitality-lighting-spec-skill/main/datasets/xiangpai_architectural_spec_catalog_70_2027.jsonl) |

Choose one format per table. A blank CSV cell corresponds to JSONL `null`. For example, filter the catalog by wall projection, then check the corridor plan and mounting height against the applicable local rules. Confirm driver compatibility and approval documents for each model with the project engineer.

[Download both tables and their documentation](https://github.com/shijie617/hospitality-lighting-spec-skill/releases/download/v1.2.0/Xiangpai-Datasets-2027.zip) · [Release notes](https://github.com/shijie617/hospitality-lighting-spec-skill/releases/tag/v1.2.0)

Xiangpai Lighting's original data and compilation are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the source, link the license and identify any changes. The skill, calculator and code examples use the [MIT License](LICENSE). Third-party standards, images and linked documents retain their own terms.

## Open benchmark · v1.1.0

The [2027 hospitality lighting benchmark](benchmarks/README.md) adds five market profiles (US, CA, UK, EU and AU), five hotel tasks and two reproducible crate examples. Review voltage, safety evidence, lamp bases, controls, corridor projection, wet locations, illuminance and factory planning in one schedule.

Use the [JSON reference](benchmarks/2027-hospitality-lighting-compliance-benchmark.json) for nested data or the [25-row CSV](benchmarks/2027-hospitality-lighting-compliance-benchmark.csv) for a room schedule. The [published benchmark](https://www.xiangpailighting.com/2027-global-hospitality-lighting-voltage-ada-compliance-benchmark/) explains the design assumptions and links to [model tear sheets](https://www.xiangpailighting.com/spec-sheets/). The new offline tests compare every export row, check dual units and verify source coverage. The existing CLI defaults are unchanged.

## Install

```sh
npx skills add shijie617/hospitality-lighting-spec-skill --skill hospitality-lighting-spec
```

For a local checkout, use `npx skills add . --list` to check discovery. To run the calculator directly, start at the repository root and use the commands below. Each success prints one JSON object to stdout. Invalid input exits with code 2 and a JSON error on stderr.

## Five offline checks

| Design question | Output |
|---|---|
| Will a chandelier fit? | Diameter, fixed-table or walking clearance, available drop and support checks in inches and millimetres |
| How much light must reach the room? | Maintained lux and fc, delivered lumens, shade-adjusted source lumens and fixture count |
| Which color brief suits the space? | A CCT and minimum CRI starting point for lobbies, guest rooms, corridors and restaurants |
| What needs approval? | US wall projection screen, AC driver range check and US, CA, EU, UK or AU evidence checklist |
| How much shipping space is needed? | Crate volume, gross mass, 20GP/40HQ door and load limits, LCL or FCL scenarios and sample timing |

## Reproducible examples

```sh
calc=skills/hospitality-lighting-spec/scripts/lighting_calc.py
python3 "$calc" chandelier-sizing --unit ft --length 18 --width 14 --ceiling 10 --table-width 4 --table-length 8 --body-height 2 --min-suspension 1
python3 "$calc" lumen-budget --unit m2 --area 48 --space lobby --shade opal-glass --fixture-lm 2500
python3 "$calc" compliance-check --unit mm --market US --zone corridor --projection 102 --height 1600
python3 "$calc" boq-cbm --unit cm --type chandelier --length 80 --width 80 --height 60 --quantity 12 --net-kg 22
```

| Case | Expected result |
|---|---|
| Fixed dining table | 32 in (812.8 mm) diameter, 30 in above the table, 60 in maximum total drop |
| Lobby | 200 lx (18.580608 fc), 20,000 delivered lm, 33,334 source lm, 8 fixtures at 3000 K and CRI ≥90 |
| US corridor | `exceeds_limit` by 0.4 mm. Four inches is exactly 101.6 mm. The ADA text prints 100 mm. |
| Twelve upright crates | 8.237231 m³, 659.17 kg gross, one 20GP with 12 single-layer slots |

Use `--help` after any subcommand for options. See [the skill](skills/hospitality-lighting-spec/SKILL.md) for formulas, material factors and packing assumptions, and [the electrical and ADA reference](skills/hospitality-lighting-spec/references/electrical-ada-standards.md) for primary sources. These are planning estimates. Verify photometry, structural support, local requirements and final packing before procurement.

## Coding agent workflow

A schedule generator can keep a room ID with the input assumptions and consume the delivered fixture count. This regression example catches a second application of shade loss. Run it from the repository root.

```python
import json
import subprocess
import sys

calc = "skills/hospitality-lighting-spec/scripts/lighting_calc.py"
args = ["lumen-budget", "--unit", "m2", "--area", "48", "--space", "lobby",
        "--shade", "opal-glass", "--fixture-lm", "2500"]
result = json.loads(subprocess.check_output([sys.executable, calc, *args]))
row = {"room": "L01", "qty": result["fixture_count"], "cct_k": result["cct_k"],
       "cri_min": result["cri_min"], "delivered_lm": result["luminaire_lm"]}
assert row == {"room": "L01", "qty": 8, "cct_k": 3000, "cri_min": 90, "delivered_lm": 20000}
print(json.dumps(row))
```

Run `python3 -m unittest discover -s tests -v` for the full suite. Flag failed geometry, excess projection and missing model evidence for review. A passing screen covers only the tested condition.

## Optional catalog lookup

For a requested product comparison, an MCP client can connect to the Xiangpai Lighting supplier endpoint at `https://www.xiangpailighting.com/api/mcp`. Allow only `search_lighting_catalog` and `get_product_specs`. The server exposes additional actions. This skill authorizes no inquiries, submissions or purchases. Send only public product filters and model identifiers. Keep client data, drawings and credentials out of queries.

The user or a locally authorized agent starts the calculator. It reads arguments, writes JSON and makes no network requests. It does not store credentials or initiate payments. Optional lookups send the selected filters to the supplier outside the calculator. Treat catalog specifications, OEM timing and certification claims as supplier statements pending verification.

[MIT License](LICENSE) · Copyright 2027 shijie617
