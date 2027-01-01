"""Regression tests for the public CLI and its calculation boundaries."""

import argparse
import importlib.util
import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path


SCRIPT = (Path(__file__).resolve().parents[1] / "skills" / "hospitality-lighting-spec"
          / "scripts" / "lighting_calc.py")
SPEC = importlib.util.spec_from_file_location("lighting_calc", SCRIPT)
calc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(calc)


def run_cli(command, **options):
    """Use the real parser and JSON writer without launching a process for each case."""
    args = [command]
    for key, value in options.items():
        if value is None or value is False:
            continue
        args.append("--" + key.replace("_", "-"))
        if value is not True:
            args.append(str(value))
    output = io.StringIO()
    with redirect_stdout(output):
        calc.main(args)
    data = json.loads(output.getvalue())
    if data["command"] != command:
        raise AssertionError(data)
    return data


def size(**options):
    defaults = dict(unit="ft", length=18, width=14, ceiling=10)
    return run_cli("chandelier-sizing", **{**defaults, **options})


def light(**options):
    defaults = dict(unit="m2", area=48, space="lobby", shade="opal-glass")
    return run_cli("lumen-budget", **{**defaults, **options})


def check(**options):
    defaults = dict(unit="in", market="US", zone="corridor", projection=4, height=60)
    return run_cli("compliance-check", **{**defaults, **options})


def pack(**options):
    defaults = dict(unit="cm", type="chandelier", length=80, width=80, height=60,
                    quantity=12, net_kg=22)
    return run_cli("boq-cbm", **{**defaults, **options})


class CommandLineTests(unittest.TestCase):
    def test_real_process_returns_repeatable_json_from_any_directory(self):
        examples = [
            ("chandelier-sizing --unit ft --length 18 --width 14 --ceiling 10 "
             "--table-width 4 --table-length 8", "recommended_diameter", {"in": 32, "mm": 812.8}),
            ("lumen-budget --unit m2 --area 48 --space lobby --shade opal-glass "
             "--fixture-lm 2500", "fixture_count", 8),
            ("compliance-check --market US --zone corridor --unit mm "
             "--projection 102 --height 1600", "frequency_hz", 60),
            ("boq-cbm --unit cm --type chandelier --length 80 --width 80 --height 60 "
             "--quantity 12 --net-kg 22", "total_gross_kg", 659.17),
        ]
        for command, key, expected in examples:
            with self.subTest(command=command):
                args = [sys.executable, str(SCRIPT)] + command.split()
                first = subprocess.run(args, cwd=SCRIPT.parent, capture_output=True, check=True)
                second = subprocess.run(args, cwd=SCRIPT.parents[3], capture_output=True, check=True)
                self.assertEqual(first.stderr, b"")
                self.assertEqual(first.stdout, second.stdout)
                self.assertEqual(len(first.stdout.splitlines()), 1)
                data = json.loads(first.stdout)
                self.assertEqual(data["command"], command.split()[0])
                self.assertEqual(data[key], expected)

    def test_invalid_arguments_use_json_on_stderr_only(self):
        cases = [
            "", "unknown", "lumen-budget --area 2", "chandelier-sizing --unit yd",
            "compliance-check --market XX", "boq-cbm --quantity 1.5",
            "lumen-budget --unit m2 --space lobby --shade linen --area 1 --cu 0",
            "lumen-budget --unit m2 --space lobby --shade linen --area 1 --llf 1.1",
            "lumen-budget --unit m2 --space lobby --shade linen --area 1 --transmittance 0",
            "boq-cbm --unit cm --type sconce --length 20 --width 10 --height 30 "
            "--quantity 1 --stack-layers 0",
            "lumen-budget --area 1 --space lobby --shade linen --unit m2 --fi 2",
            "compliance-check --unit mm --market US --zone dry --projection -1 --height 1",
            "chandelier-sizing --unit m --length 4 --width 3 --ceiling 3 --table-length 2",
            "chandelier-sizing --unit m --length 4 --width 3 --ceiling 3 --table-height 1",
            "chandelier-sizing --unit m --length 4 --width 3 --ceiling 3 --table-width 3.1",
            "chandelier-sizing --unit m --length 4 --width 3 --ceiling 3 "
            "--table-width 1 --table-height 3",
        ]
        for case in cases:
            with self.subTest(case=case):
                out, err = io.StringIO(), io.StringIO()
                with redirect_stdout(out), redirect_stderr(err), self.assertRaises(SystemExit) as exc:
                    calc.main(case.split())
                self.assertEqual(exc.exception.code, 2)
                self.assertEqual(out.getvalue(), "")
                self.assertTrue(json.loads(err.getvalue())["error"])

    def test_numeric_contract(self):
        for function, bad_values in [
            (calc.positive, ["0", "nan", "inf", "-1", "1e3", ".1", "1.1234567", "1000001"]),
            (calc.fraction, ["0", "1.000001", "-0.2"]),
            (calc.count, ["0", "01", "2.0", "-1", "1000001"]),
        ]:
            for value in bad_values:
                with self.subTest(function=function.__name__, value=value):
                    with self.assertRaises(argparse.ArgumentTypeError):
                        function(value)
        self.assertEqual(calc.measure("0"), 0)
        self.assertEqual(calc.fraction("1"), 1)
        self.assertEqual(calc.count("1000000"), 1000000)


class ChandelierTests(unittest.TestCase):
    def test_open_floor_and_table_use_different_clearances(self):
        open_floor = size()
        self.assertEqual(open_floor["min_floor_to_bottom"], {"in": 84, "mm": 2133.6})
        self.assertIsNone(open_floor["min_table_to_bottom"])
        self.assertIsNone(open_floor["table_diameter_band"])
        self.assertEqual(open_floor["max_total_drop"]["in"], 36)
        dining = size(table_width=4, table_length=8)
        self.assertEqual(dining["room_rule_diameter"]["in"], 32)
        self.assertEqual(dining["recommended_diameter"], {"in": 32, "mm": 812.8})
        self.assertEqual(dining["min_floor_to_bottom"], {"in": 60, "mm": 1524})
        self.assertEqual(dining["min_table_to_bottom"], {"in": 30, "mm": 762})
        self.assertEqual([p["in"] for p in dining["table_diameter_band"]], [24, 32])

    def test_room_and_table_metric_equivalence(self):
        self.assertEqual(size(table_width=4, table_length=8),
                         size(unit="m", length=5.4864, width=4.2672, ceiling=3.048,
                              table_width=1.2192, table_length=2.4384, table_height=0.762))

    def test_short_table_axis_clamps_both_ends(self):
        self.assertEqual(size(table_width=8, table_length=3)["recommended_diameter"]["in"], 24)
        self.assertEqual(size(table_width=6)["recommended_diameter"]["in"], 36)
        self.assertEqual(size(table_width=4, table_height=3)["min_floor_to_bottom"]["in"], 66)

    def test_drop_fit_includes_suspension(self):
        fit = size(body_height=2.5, min_suspension=0.5)
        self.assertTrue(fit["geometry_fits"])
        self.assertEqual(fit["required_drop"], fit["max_total_drop"])
        for result in (size(body_height=2.5, min_suspension=0.500001), size(ceiling=7),
                       size(ceiling=6), size(length=22, width=2)):
            with self.subTest(result=result):
                self.assertFalse(result["geometry_fits"])
                self.assertIsNone(result["recommended_diameter"])
                self.assertGreaterEqual(result["max_total_drop"]["mm"], 0)

    def test_tall_space_adds_support_review(self):
        normal = size(ceiling=11.999999)["suspension_review"]
        tall = size(ceiling=12)["suspension_review"]
        self.assertGreater(len(tall), len(normal))
        self.assertIn("restraint", " ".join(tall))


class LumenTests(unittest.TestCase):
    def test_delivered_lumens_drive_quantity(self):
        data = light(fixture_lm=2500)
        self.assertEqual(data["target_fc"], 18.580608)
        self.assertEqual(data["luminaire_lm"], 20000)
        self.assertEqual(data["source_lm"], 33334)
        self.assertEqual(data["fixture_count"], 8)
        self.assertEqual(light(fixture_lm=2499)["fixture_count"], 9)
        self.assertIsNone(light()["fixture_count"])

    def test_all_room_profiles_and_shade_losses(self):
        profiles = {"lobby": (200, 3000, 90), "guest-room": (150, 2700, 90),
                    "corridor": (100, 3000, 90), "restaurant": (100, 2700, 95)}
        # At 48 m², CU 0.6 and LLF 0.8 produce 100 delivered lm per target lux.
        for space, (lux, cct, cri) in profiles.items():
            for material, pct in {"alabaster": 35, "opal-glass": 60,
                                  "linen": 50, "clear-glass": 90}.items():
                with self.subTest(space=space, material=material):
                    data = light(space=space, shade=material)
                    self.assertEqual((data["target_lux"], data["cct_k"], data["cri_min"]),
                                     (lux, cct, cri))
                    self.assertEqual(data["transmittance"], pct / 100)
                    self.assertEqual(data["luminaire_lm"], 100 * lux)
                    self.assertEqual(data["source_lm"], (10000 * lux + pct - 1) // pct)

    def test_square_feet_conversion(self):
        imp = light(area=100, unit="ft2")
        self.assertEqual(imp["area_m2"], 9.290304)
        self.assertEqual(imp, light(area=9.290304))

    def test_no_intermediate_rounding_or_double_shade_loss(self):
        data = light(area=1, target_lux=1.2, cu=1, llf=1, transmittance=0.5, fixture_lm=1.2)
        self.assertEqual((data["luminaire_lm"], data["source_lm"], data["fixture_count"]),
                         (2, 3, 1))
        no_loss = light(cu=1, llf=1, transmittance=1)
        self.assertEqual(no_loss["source_lm"], 9600)
        self.assertEqual(no_loss["luminaire_lm"], 9600)


class ComplianceTests(unittest.TestCase):
    def test_projection_boundary_and_metric_rounding(self):
        for depth, status, delta in [(0, "within_limit", 101.6), (100, "within_limit", 1.6),
                                     (101.6, "within_limit", 0), (101.600001, "exceeds_limit", -0.000001),
                                     (102, "exceeds_limit", -0.4)]:
            with self.subTest(depth=depth):
                ada = check(unit="mm", projection=depth, height=1600)["ada_307_2"]
                self.assertEqual(ada["status"], status)
                self.assertEqual(ada["margin_mm"], delta)
                self.assertEqual(ada["limit"], {"in": 4, "mm": 101.6})
                self.assertEqual(ada["printed_limit_mm"], 100)
        self.assertEqual(check(), check(unit="mm", height=1524, projection=101.6))

    def test_height_band_is_open_below_and_closed_above(self):
        for height, active in [(26, False), (27, False), (27.000001, True),
                               (80, True), (80.000001, False), (90, False)]:
            with self.subTest(height=height):
                ada = check(height=height, projection=5)["ada_307_2"]
                self.assertEqual(ada["status"], "exceeds_limit" if active else "outside_height_band")
                self.assertEqual(ada["margin_mm"], -25.4 if active else None)

    def test_location_and_route_are_independent(self):
        for zone in ("dry", "wet"):
            with self.subTest(zone=zone):
                off = check(zone=zone)
                self.assertEqual(off["ada_307_2"]["status"], "route_not_declared")
                self.assertIsNone(off["ada_307_2"]["margin_mm"])
                on = check(zone=zone, on_route=True)
                self.assertEqual(on["ada_307_2"]["status"], "within_limit")
                self.assertTrue(on["ada_307_2"]["on_route"])
                self.assertIn(zone, " ".join(on["checklist"]))
        self.assertIn("IP", " ".join(check(zone="wet")["checklist"]))

    def test_missing_nameplate_keeps_supply_unverified(self):
        data = check(market="CA", supply_v=347)["driver_check"]
        self.assertEqual(data["status"], "unverified")
        self.assertFalse(data["uses_nominal_v"])
        self.assertTrue(data["uses_nominal_hz"])
        self.assertEqual((data["supply_v"], data["supply_hz"]), (347, 60))
        self.assertIsNone(data["voltage_in_range"])
        self.assertIsNone(data["frequency_supported"])

    def test_driver_bounds_and_frequency(self):
        plate = dict(driver_min_v=100, driver_max_v=240, driver_hz="50/60")
        for v in (100, 120, 230, 240):
            data = check(supply_v=v, **plate)["driver_check"]
            self.assertEqual(data["status"], "matches_inputs")
        for v in (99, 240.000001, 277, 347):
            data = check(supply_v=v, **plate)["driver_check"]
            self.assertEqual(data["status"], "mismatch")
            self.assertFalse(data["voltage_in_range"])
            self.assertTrue(data["frequency_supported"])
        fixed = dict(driver_min_v=230, driver_max_v=230, driver_hz=50)
        self.assertEqual(check(market="EU", **fixed)["driver_check"]["status"], "matches_inputs")
        mismatch = check(market="EU", supply_hz=60, **fixed)["driver_check"]
        self.assertTrue(mismatch["voltage_in_range"])
        self.assertFalse(mismatch["frequency_supported"])
        self.assertEqual(mismatch["status"], "mismatch")

    def test_invalid_nameplate_groups(self):
        for options in (dict(driver_hz=60), dict(driver_min_v=110, driver_max_v=120),
                        dict(driver_min_v=240, driver_max_v=110, driver_hz="50/60"),
                        dict(driver_min_v=100, driver_max_v=240, driver_hz="50-60")):
            with self.subTest(options=options):
                err = io.StringIO()
                with redirect_stderr(err), self.assertRaises(SystemExit) as exc:
                    check(**options)
                self.assertEqual(exc.exception.code, 2)
                self.assertTrue(json.loads(err.getvalue())["error"])

    def test_market_supply_and_evidence(self):
        rows = {"US": (120, 60, ["UL 1598"]), "CA": (120, 60, ["cUL", "CSA"]),
                "EU": (230, 50, ["CE", "EN 60598"]), "UK": (230, 50, ["UKCA", "UKNI"]),
                "AU": (230, 50, ["AS/NZS 60598", "SAA", "RCM"])}
        for market, (volts, hz, marks) in rows.items():
            with self.subTest(market=market):
                data = check(market=market)
                self.assertEqual((data["nominal_v"], data["frequency_hz"]), (volts, hz))
                for mark in marks:
                    self.assertIn(mark, " ".join(data["checklist"]))
                if market != "US":
                    self.assertEqual(data["ada_307_2"]["status"], "local_code_review")
                    self.assertIsNone(data["ada_307_2"]["margin_mm"])


class PackingTests(unittest.TestCase):
    def test_padded_crate_and_unrounded_totals(self):
        data = pack()
        self.assertEqual(data["crate_lwh_mm"], [924, 924, 804])
        self.assertEqual(data["unit_cbm"], 0.686436)
        self.assertEqual(data["total_cbm"], 8.237231)
        self.assertFalse(data["net_estimated"])
        self.assertEqual(data["net_kg_each"], 22)
        self.assertEqual(data["tare_kg_each"], 32.931)
        self.assertEqual(data["gross_kg_each"], 54.931)
        self.assertEqual(data["total_gross_kg"], 659.17)
        self.assertEqual(data["oem_planning"]["production_days_after_approval"], [20, 25])
        self.assertEqual(data["oem_planning"]["prototype_days_after_cad_if_needed"], [7, 10])

    def test_inch_conversion(self):
        self.assertEqual(pack(unit="in", length=10, width=20, height=30),
                         pack(length=25.4, width=50.8, height=76.2))

    def test_mass_floors_and_density_estimates(self):
        for kind, floor, density in [("sconce", 1, 85), ("chandelier", 8, 60),
                                     ("pendant", 2, 45), ("ceiling", 3, 65)]:
            with self.subTest(kind=kind):
                tiny = pack(type=kind, net_kg=None, length=1, width=1, height=1)
                cube = pack(type=kind, net_kg=None, length=100, width=100, height=100)
                self.assertTrue(tiny["net_estimated"])
                self.assertEqual(tiny["net_kg_each"], floor)
                self.assertEqual(cube["net_kg_each"], density)

    def test_grid_rotation_and_stack_limit(self):
        data = pack()["capacity"]
        self.assertEqual(data["20GP"], {"grid_units": 12, "payload_units": 515,
                                        "units_per_container": 12})
        self.assertEqual(data["40HQ"]["grid_units"], 26)
        stacked = pack(stack_layers=10)["capacity"]
        self.assertEqual(stacked["20GP"]["grid_units"], 24)
        self.assertEqual(stacked["40HQ"]["grid_units"], 78)
        # A 1000 x 1800 mm base fits six across the rotated plan and five otherwise.
        rotated = pack(length=87.6, width=167.6)
        self.assertEqual(rotated["capacity"]["20GP"]["grid_units"], 6)

    def test_door_limits_precede_interior_limits(self):
        exact = pack(height=207.6)["capacity"]
        self.assertEqual(exact["20GP"]["grid_units"], 12)
        tall = pack(height=207.600001)["capacity"]
        self.assertEqual(tall["20GP"]["grid_units"], 0)
        self.assertEqual(tall["40HQ"]["grid_units"], 26)
        for oversized in (pack(height=238.100001), pack(length=221.600001, width=221.600001)):
            self.assertEqual(oversized["freight"], {"mode": "special_review", "containers": None})

    def test_payload_can_limit_or_exclude_a_container(self):
        heavy = pack(net_kg=10000, quantity=3)
        self.assertEqual(heavy["capacity"]["20GP"]["units_per_container"], 2)
        self.assertEqual(heavy["capacity"]["40HQ"]["units_per_container"], 2)
        self.assertEqual(heavy["freight"]["containers"], {"20GP": 2, "40HQ": 0})
        self.assertEqual(pack(net_kg=30000)["freight"]["mode"], "special_review")

    def test_mixed_container_strategy(self):
        self.assertEqual(pack(quantity=6)["freight"]["mode"], "LCL")
        for qty, n20, n40 in [(7, 1, 0), (12, 1, 0), (13, 0, 1), (26, 0, 1),
                              (27, 1, 1), (38, 1, 1), (39, 0, 2), (53, 1, 2)]:
            with self.subTest(quantity=qty):
                plan = pack(quantity=qty)["freight"]
                self.assertEqual(plan["mode"], "FCL")
                self.assertEqual(plan["containers"], {"20GP": n20, "40HQ": n40})

    def test_lcl_thresholds_are_inclusive(self):
        capacities = {"20GP": {"units_per_container": 20}, "40HQ": {"units_per_container": 45}}
        self.assertEqual(calc.freight(10, capacities, 15, 10000)["mode"], "LCL")
        self.assertEqual(calc.freight(10, capacities, 15.001, 10000)["mode"], "FCL")
        self.assertEqual(calc.freight(10, capacities, 15, 10001)["mode"], "FCL")
        self.assertEqual(calc.freight(11, capacities, 15, 10000)["mode"], "FCL")


if __name__ == "__main__":
    unittest.main()
