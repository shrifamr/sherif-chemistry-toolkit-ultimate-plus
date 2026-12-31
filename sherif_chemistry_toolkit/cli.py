"""Command-line interface for Sherif Chemistry Toolkit (no GUI required)."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .core import (
    COMMON_GAS_CONSTANTS,
    SPECIALTIES,
    calculate_text,
    convert_unit,
    grubbs_outlier_test,
    propagate_uncertainty,
    van_der_waals_pressure,
)
from .core.legacy_replacements import balance_equation


def _parse_kv_pairs(pairs: Sequence[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for pair in pairs:
        if "=" not in pair:
            raise ValueError(f"Expected KEY=VALUE, got {pair!r}.")
        k, v = pair.split("=", 1)
        result[k.strip()] = v.strip()
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="sherif-chem",
        description="Sherif Chemistry Toolkit CLI — offline deterministic chemistry engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="List all available specialty calculators.")

    p_calc = sub.add_parser("calc", help="Run a specialty calculator.")
    p_calc.add_argument("calc_id", help="Calculator ID (e.g., formula_mass, ideal_gas, api_from_sg).")
    p_calc.add_argument("inputs", nargs="+", help="Input pairs as KEY=VALUE.")

    p_unit = sub.add_parser("convert", help="Convert between compatible scientific units.")
    p_unit.add_argument("value", type=float)
    p_unit.add_argument("from_unit")
    p_unit.add_argument("to_unit")

    p_bal = sub.add_parser("balance", help="Balance a chemical equation using exact SymPy algebra.")
    p_bal.add_argument("equation", help='e.g. "H2 + O2 -> H2O"')

    p_unc = sub.add_parser("uncertainty", help="Propagate uncertainty analytically via SymPy.")
    p_unc.add_argument("expression", help='e.g. "m * cp * (Tf - Ti)"')
    p_unc.add_argument("--val", required=True, help='JSON dict of values, e.g. \'{"m":100,"cp":4.18}\'')
    p_unc.add_argument("--unc", required=True, help='JSON dict of uncertainties, e.g. \'{"m":0.1}\'')

    p_gas = sub.add_parser("real-gas", help="Compute van der Waals pressure for a common gas.")
    p_gas.add_argument("gas", choices=sorted(COMMON_GAS_CONSTANTS))
    p_gas.add_argument("--n", type=float, required=True, help="Moles")
    p_gas.add_argument("--T", type=float, required=True, help="Temperature (K)")
    p_gas.add_argument("--V", type=float, required=True, help="Volume (L)")

    p_grubbs = sub.add_parser("grubbs", help="Run Grubbs' outlier test on replicates (alpha=0.05).")
    p_grubbs.add_argument("values", nargs="+", type=float)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            for spec_id, spec in SPECIALTIES.items():
                print(f"[{spec_id}] {spec['title']}")
                for calc in spec["calculators"]:
                    keys = ", ".join(k for k, _label in calc["inputs"])
                    print(f"  - {calc['id']:22s} ({keys}) — {calc['name']}")
            return 0

        if args.command == "calc":
            print(calculate_text(args.calc_id, _parse_kv_pairs(args.inputs)))
            return 0

        if args.command == "convert":
            out = convert_unit(args.value, args.from_unit, args.to_unit)
            print(f"{args.value:g} {args.from_unit} = {out:.8g} {args.to_unit}")
            return 0

        if args.command == "balance":
            print(balance_equation(args.equation))
            return 0

        if args.command == "uncertainty":
            values = json.loads(args.val)
            uncs = json.loads(args.unc)
            res = propagate_uncertainty(args.expression, values, uncs)
            print(f"Result: {res.formatted} (method: {res.method})")
            if res.relative_uncertainty_pct is not None:
                print(f"Relative uncertainty: {res.relative_uncertainty_pct:.4g}%")
            for var, pct in res.contributions_pct.items():
                print(f"  contribution {var}: {pct:.2f}%")
            return 0

        if args.command == "real-gas":
            p = COMMON_GAS_CONSTANTS[args.gas]
            pressure = van_der_waals_pressure(args.n, args.T, args.V, p.vdw_a, p.vdw_b)
            print(f"{args.gas} (van der Waals): P = {pressure:.6g} atm")
            return 0

        if args.command == "grubbs":
            res = grubbs_outlier_test(args.values)
            verdict = "OUTLIER" if res.is_outlier else "not an outlier"
            print(f"Suspect: {res.suspect_value:g} -> {verdict} (G={res.g_statistic:.4f}, G_crit={res.g_critical:.4f})")
            return 0
    except Exception as exc:  # noqa: BLE001
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
