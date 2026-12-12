#!/usr/bin/env python3
"""Compare a compiled .ko against Ace 3 Pro stock ABI JSON extracted from the device."""
import argparse
import json
from pathlib import Path
import sys

_HERE = Path(__file__).resolve().parent
for _cand in (_HERE, _HERE.parents[1] / "tools" / "kernel", _HERE.parents[2] / "tools" / "kernel"):
    if (_cand / "module_abi.py").is_file():
        sys.path.insert(0, str(_cand))
        break

from module_abi import inspect


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock-json", type=Path, required=True)
    parser.add_argument("--stock-name", default="qca_cld3_kiwi_v2.ko")
    parser.add_argument("--candidate", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    stock_list = json.loads(args.stock_json.read_text(encoding="utf-8"))
    stock = next((m for m in stock_list if m["file"] == args.stock_name), None)
    if stock is None:
        raise SystemExit(f"stock module {args.stock_name} not found in {args.stock_json}")

    cand = inspect(args.candidate)
    s_ver = stock["versions"]
    c_ver = cand["versions"]

    matched = sorted(k for k, v in s_ver.items() if c_ver.get(k) == v)
    mismatches = {
        k: {"stock": v, "build": c_ver[k]}
        for k, v in sorted(s_ver.items())
        if k in c_ver and c_ver[k] != v
    }
    only_stock = sorted(set(s_ver) - set(c_ver))
    only_build = sorted(set(c_ver) - set(s_ver))

    report = {
        "stock_file": stock["file"],
        "stock_vermagic": stock["modinfo"].get("vermagic", []),
        "candidate_file": cand["file"],
        "candidate_vermagic": cand["modinfo"].get("vermagic", []),
        "stock_symbol_count": len(s_ver),
        "candidate_symbol_count": len(c_ver),
        "matched_count": len(matched),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
        "only_in_stock_count": len(only_stock),
        "only_in_stock": only_stock,
        "only_in_build_count": len(only_build),
        "only_in_build": only_build,
        "status": "PASS_CRC" if not mismatches else "FAIL_CRC",
    }

    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(f"STATUS={report['status']} matched={report['matched_count']}/{report['stock_symbol_count']} "
          f"mismatches={report['mismatch_count']} only_stock={report['only_in_stock_count']} "
          f"only_build={report['only_in_build_count']}")
    if mismatches:
        print("MISMATCHES:", json.dumps(mismatches, ensure_ascii=False, indent=2))
    return 0 if not mismatches else 1


if __name__ == "__main__":
    sys.exit(main())
