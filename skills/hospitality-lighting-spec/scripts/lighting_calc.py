#!/usr/bin/env python3
"""Offline hospitality lighting estimates. See SKILL.md for assumptions and limits."""

import argparse
import json
import re
import sys
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP, localcontext

IN_MM = D("25.4")
FT_M = D("0.3048")
FT2_M2 = FT_M ** 2
# Average maintained illuminance (lux), correlated color temperature (K), minimum CRI.
ROOMS = {"lobby": (200, 3000, 90), "guest-room": (150, 2700, 90),
         "corridor": (100, 3000, 90), "restaurant": (100, 2700, 95)}
SHADES = {"alabaster": D("0.35"), "opal-glass": D("0.60"),
          "linen": D("0.50"), "clear-glass": D("0.90")}
MARKETS = {
    "US": (120, 60, ["Check branch voltage and adopted electrical code with the AHJ.",
                      "Verify an accepted listing for the exact model, e.g. UL 1598."]),
    "CA": (120, 60, ["Check provincial approval and the installed supply.",
                     "Verify a Canadian mark such as cUL or CSA to CSA C22.2 No. 250.0."]),
    "EU": (230, 50, ["Check CE marking, EU declaration and technical file.",
                     "Assess LVD, EMC, RoHS and applicable EN 60598 parts."]),
    "UK": (230, 50, ["GB: check current CE or UKCA route and corresponding declaration.",
                     "NI: check CE and any applicable UKNI requirement.",
                     "Verify applicable BS EN 60598 parts and local wiring rules."]),
    "AU": (230, 50, ["Verify applicable AS/NZS 60598 parts, state rules and ACMA duties.",
                     "Check EESS scope and RCM obligations. SAA is one possible certifier."]),
}
# Illustrative net mass floor (kg) and kg per m³ of unpacked bounding box.
MASS = {"chandelier": (8, 60), "pendant": (2, 45), "sconce": (1, 85),
        "ceiling": (3, 65)}
# Interior L/W/H and door W/H in mm, payload kg. See carrier reference in SKILL.md.
CONTAINERS = {"20GP": (5898, 2350, 2390, 2340, 2280, 28330),
              "40HQ": (12032, 2350, 2695, 2340, 2585, 28800)}


def number(value, digits=3):
    return float(value.quantize(D(1).scaleb(-digits), rounding=ROUND_HALF_UP))


def up(value):
    return int(value.to_integral_value(rounding=ROUND_CEILING))


def pair(mm):
    return {"in": number(mm / IN_MM, 6), "mm": number(mm, 6)}


def measure(text):
    if not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,6})?", text) or D(text) > 1000000:
        raise argparse.ArgumentTypeError("expected 0 to 1000000, up to six decimal places")
    return D(text)


def positive(text):
    value = measure(text)
    if value == 0:
        raise argparse.ArgumentTypeError("must be positive")
    return value


def fraction(text):
    value = positive(text)
    if value > 1:
        raise argparse.ArgumentTypeError("factor must be in (0, 1]")
    return value


def count(text):
    if not re.fullmatch(r"[1-9][0-9]{0,6}", text) or int(text) > 1000000:
        raise argparse.ArgumentTypeError("expected an integer from 1 to 1000000")
    return int(text)


def chandelier(a):
    scale = FT_M * 1000 if a.unit == "ft" else D(1000)
    length, width, ceiling = (v * scale for v in (a.length, a.width, a.ceiling))
    # One inch of diameter per foot of combined room length and width.
    room_diameter = (length + width) / 12
    diameter = room_diameter
    table_band = gap = None
    floor_min = 84 * IN_MM
    if a.table_width is not None:
        table = sorted([a.table_width * scale, (a.table_length or a.table_width) * scale])
        top = a.table_height * scale if a.table_height else 30 * IN_MM
        if any(t > r for t, r in zip(table, sorted([length, width]))) or top >= ceiling:
            raise ValueError("table must fit the room and sit below the mounting plane")
        low, high = table[0] / 2, table[0] * 2 / 3
        diameter = min(high, max(low, room_diameter))
        table_band = [pair(low), pair(high)]
        gap = 30 * IN_MM
        floor_min = top + gap
    elif a.table_height is not None or a.table_length is not None:
        raise ValueError("--table-length and --table-height require --table-width")

    available = ceiling - floor_min
    required = (a.body_height + a.min_suspension) * scale
    fits = available > 0 and available >= required and diameter < min(length, width)
    notes = ["Verify mass, rated fixings, canopy and structural support with the engineer.",
             "Check sway, services, sprinklers, sightlines and maintenance access."]
    if ceiling >= 12 * FT_M * 1000:
        notes.append("Tall space: review drop, lateral restraint and safe lift access.")
    if gap is not None:
        notes.append("Use table clearance only above a fixed table outside circulation.")
    if not fits:
        notes.append("Revise the layout or use a lower-profile fixture before selection.")
    return {"room_rule_diameter": pair(room_diameter), "table_diameter_band": table_band,
            "recommended_diameter": pair(diameter) if fits else None,
            "min_floor_to_bottom": pair(floor_min), "min_table_to_bottom": pair(gap) if gap else None,
            "max_total_drop": pair(max(D(0), available)), "required_drop": pair(required),
            "geometry_fits": fits, "suspension_review": notes}


def lumen(a):
    target, cct, cri = ROOMS[a.space]
    lux = a.target_lux or D(target)
    area = a.area * (FT2_M2 if a.unit == "ft2" else 1)
    tau = a.transmittance or SHADES[a.shade]
    emitted = area * lux / (a.cu * a.llf)
    source = emitted / tau
    return {"space": a.space, "area_m2": number(area, 8), "shade": a.shade,
            "target_lux": number(lux, 6), "target_fc": number(lux * FT2_M2, 6),
            "cu": float(a.cu), "llf": float(a.llf), "transmittance": float(tau),
            "luminaire_lm": up(emitted), "source_lm": up(source),
            "fixture_count": up(emitted / a.fixture_lm) if a.fixture_lm else None,
            "cct_k": cct, "cri_min": cri,
            "review": "Use luminaire_lm with delivered photometry. Verify uniformity and glare."}


def driver_check(a, volts, hz):
    """Compare discrete nameplate frequencies and an inclusive AC voltage range."""
    branch_v = a.supply_v if a.supply_v is not None else D(volts)
    branch_hz = a.supply_hz if a.supply_hz is not None else hz
    result = {"supply_v": float(branch_v), "supply_hz": branch_hz,
              "uses_nominal_v": a.supply_v is None, "uses_nominal_hz": a.supply_hz is None,
              "status": "unverified", "voltage_in_range": None, "frequency_supported": None}
    fields = (a.driver_min_v, a.driver_max_v, a.driver_hz)
    if all(v is None for v in fields):
        return result
    if any(v is None for v in fields):
        raise ValueError("provide --driver-min-v, --driver-max-v and --driver-hz together")
    if a.driver_min_v > a.driver_max_v:
        raise ValueError("minimum driver voltage exceeds maximum")
    v_ok = a.driver_min_v <= branch_v <= a.driver_max_v
    hz_ok = str(branch_hz) in a.driver_hz.split("/")
    result.update({"driver_v_range": [float(a.driver_min_v), float(a.driver_max_v)],
                   "driver_hz": a.driver_hz, "voltage_in_range": v_ok,
                   "frequency_supported": hz_ok,
                   "status": "matches_inputs" if v_ok and hz_ok else "mismatch"})
    return result


def compliance(a):
    volts, hz, checks = MARKETS[a.market]
    scale = IN_MM if a.unit == "in" else D(1)
    depth, edge = a.projection * scale, a.height * scale
    route = a.zone == "corridor" or a.on_route
    limit = 4 * IN_MM
    if a.market != "US":
        status = "local_code_review"
    elif not route:
        status = "route_not_declared"
    elif not (27 * IN_MM < edge <= 80 * IN_MM):
        status = "outside_height_band"
    else:
        status = "exceeds_limit" if depth > limit else "within_limit"
    if a.zone == "wet":
        location = "Verify wet-location suitability, seals, exposure, zone and required IP rating."
    elif a.zone == "dry":
        location = "Confirm dry conditions and fixture suitability. Reassess any moisture."
    else:
        location = "Check actual moisture exposure, egress width and emergency lighting separately."
    return {"market": a.market, "zone": a.zone, "nominal_v": volts, "frequency_hz": hz,
            "driver_check": driver_check(a, volts, hz),
            "checklist": checks + [location, "Verify driver input, dimming, grounding and local approval."],
            "ada_307_2": {"status": status, "on_route": route, "projection": pair(depth),
                          "leading_edge": pair(edge), "limit": pair(limit), "printed_limit_mm": 100,
                          "margin_mm": number(limit - depth, 6) if status in
                          ("within_limit", "exceeds_limit") else None,
                          "review": "US wall objects only. Check printed metric values, tolerances, "
                                    "route width and separate 80 in vertical clearance under 307.4."}}


def capacity(container, crate, gross, layers):
    length, width, height, door_w, door_h, payload = container
    x, y, z = crate
    grid = 0
    for along, across in ((x, y), (y, x)):
        if across <= door_w and z <= door_h:
            slots = int(length // along) * int(width // across) * min(layers, int(height // z))
            grid = max(grid, slots)
    weight_limit = int(payload // gross)
    return {"grid_units": grid, "payload_units": weight_limit,
            "units_per_container": min(grid, weight_limit)}


def freight(qty, capacities, cbm, mass):
    small, large = (capacities[key]["units_per_container"] for key in ("20GP", "40HQ"))
    if not large and not small:
        return {"mode": "special_review", "containers": None}
    if qty * 2 <= small and cbm <= 15 and mass <= 10000:
        return {"mode": "LCL", "containers": None}
    # Minimize box count, then prefer the smaller box for any spare capacity.
    if large <= small:
        return {"mode": "FCL", "containers": {"20GP": (qty + small - 1) // small, "40HQ": 0}}
    boxes = (qty + large - 1) // large
    n20 = (boxes * large - qty) // (large - small)
    return {"mode": "FCL", "containers": {"20GP": n20, "40HQ": boxes - n20}}


def boq(a):
    scale = IN_MM if a.unit == "in" else D(10)
    dims = [v * scale for v in (a.length, a.width, a.height)]
    # One padded shell per fixture. Add skids to external height only.
    x, y, z = [(v + 124) / 1000 for v in dims]
    crate = (x * 1000, y * 1000, z * 1000 + 80)
    unit_cbm = x * y * (z + D("0.08"))
    floor, density = MASS[a.type]
    net = a.net_kg or max(D(floor), density * dims[0] * dims[1] * dims[2] / 10**9)
    tare = 2 * (x*y + y*z + z*x) * D("6.6") + 4
    gross = net + tare
    total_cbm, total_kg = unit_cbm * a.quantity, gross * a.quantity
    capacities = {name: capacity(c, crate, gross, a.stack_layers)
                  for name, c in CONTAINERS.items()}
    return {"type": a.type, "quantity": a.quantity, "crate_lwh_mm": [number(v, 6) for v in crate],
            "unit_cbm": number(unit_cbm, 6), "total_cbm": number(total_cbm, 6),
            "net_kg_each": number(net), "net_estimated": a.net_kg is None,
            "tare_kg_each": number(tare), "gross_kg_each": number(gross),
            "total_gross_kg": number(total_kg), "stack_layers": a.stack_layers,
            "capacity": capacities, "freight": freight(a.quantity, capacities, total_cbm, total_kg),
            "oem_planning": {"basis": "Catalog production and custom sample examples",
                             "production_days_after_approval": [20, 25],
                             "prototype_days_after_cad_if_needed": [7, 10],
                             "review": "Illustrative only. Confirm custom batch lead time and transit."},
            "review": "Verify packed size, weighing, stack rating, door clearance, payload and bracing."}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, json.dumps({"error": message}) + "\n")


def parser():
    root = Parser(description=__doc__, allow_abbrev=False)
    sub = root.add_subparsers(dest="command", required=True)

    def command(name, function, help_text, units):
        p = sub.add_parser(name, help=help_text, description=help_text, allow_abbrev=False)
        p.set_defaults(run=function)
        p.add_argument("--unit", choices=units, required=True, help="applies to all dimensions or area")
        return p

    p = command("chandelier-sizing", chandelier, "Size a fixture and screen the available drop.", ["m", "ft"])
    for key in ("length", "width", "ceiling"):
        p.add_argument("--" + key, type=positive, required=True)
    p.add_argument("--table-width", type=positive, help="short side or diameter of a fixed table")
    p.add_argument("--table-length", type=positive)
    p.add_argument("--table-height", type=positive, help="default is 30 inches in the selected unit")
    p.add_argument("--body-height", type=positive, default=D(0), help="include canopy depth")
    p.add_argument("--min-suspension", type=measure, default=D(0), help="shortest usable suspension")

    p = command("lumen-budget", lumen, "Estimate source and delivered lumens.", ["m2", "ft2"])
    p.add_argument("--area", type=positive, required=True)
    p.add_argument("--space", choices=ROOMS, required=True)
    p.add_argument("--shade", choices=SHADES, required=True)
    p.add_argument("--target-lux", type=positive, help="override the maintained average")
    p.add_argument("--cu", type=fraction, default=D("0.60"), help="coefficient of utilization")
    p.add_argument("--llf", type=fraction, default=D("0.80"), help="light loss factor")
    p.add_argument("--transmittance", type=fraction, help="measured shade transmission")
    p.add_argument("--fixture-lm", type=positive, help="delivered lumens per complete luminaire")

    p = command("compliance-check", compliance, "Screen a wall fixture and list evidence to verify.", ["mm", "in"])
    p.add_argument("--market", choices=MARKETS, required=True)
    p.add_argument("--zone", choices=["dry", "wet", "corridor"], required=True)
    p.add_argument("--on-route", action="store_true", help="also check a dry or wet circulation path")
    p.add_argument("--supply-v", type=positive, help="actual branch voltage, defaults to market nominal")
    p.add_argument("--supply-hz", type=int, choices=[50, 60], help="actual branch frequency")
    p.add_argument("--driver-min-v", type=positive, help="lower nameplate AC input voltage")
    p.add_argument("--driver-max-v", type=positive, help="upper nameplate AC input voltage")
    p.add_argument("--driver-hz", choices=["50", "60", "50/60"], help="nameplate input frequency")
    p.add_argument("--projection", type=measure, required=True, help="maximum intrusion into path")
    p.add_argument("--height", type=positive, required=True, help="leading edge above finished floor")

    p = command("boq-cbm", boq, "Estimate one line of individually crated fixtures.", ["cm", "in"])
    p.add_argument("--type", choices=MASS, required=True)
    for key in ("length", "width", "height"):
        p.add_argument("--" + key, type=positive, required=True, help="unpacked transport dimension")
    p.add_argument("--quantity", type=count, required=True)
    p.add_argument("--net-kg", type=positive, help="measured mass of one fixture")
    p.add_argument("--stack-layers", type=count, default=1, help="verified maximum layers, default 1")
    return root


def main(argv=None):
    cli = parser()
    args = cli.parse_args(argv)
    with localcontext() as ctx:
        ctx.prec = 64
        try:
            result = args.run(args)
        except ValueError as error:
            cli.error(str(error))
        print(json.dumps({"command": args.command, **result}, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main(sys.argv[1:])
