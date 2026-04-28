"""
bharatpin/cli.py
----------------
Command-line interface for bharatpin.

Commands
--------
  bharatpin lookup  <pincode>
  bharatpin search  <area>  [--state S] [--district D] [--top N]
  bharatpin nearby  <pincode> [--radius R] [--state S]
  bharatpin distance <pincode1> <pincode2>
  bharatpin validate <pincode> [--district D] [--state S]
  bharatpin tier    <pincode>
  bharatpin stats

Examples
--------
  bharatpin lookup 360001
  bharatpin search rajkot
  bharatpin search mumbai --state Maharashtra --top 5
  bharatpin nearby 360001 --radius 20
  bharatpin distance 360001 110001
  bharatpin validate 380001 --district Ahmedabad --state Gujarat
  bharatpin tier 110001
  bharatpin stats
"""

from __future__ import annotations

import argparse
import json
import sys


def _print(obj, pretty: bool = True) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False) if pretty else obj)


# ── Command handlers ───────────────────────────────────────────────────────────

def cmd_lookup(args) -> None:
    from bharatpin.core import get_pincode_info
    result = get_pincode_info(args.pincode)
    if result is None:
        print(f"❌  Pincode '{args.pincode}' not found.", file=sys.stderr)
        sys.exit(1)
    _print(result)


def cmd_search(args) -> None:
    from bharatpin.search import search_area
    results = search_area(
        args.name,
        state    = args.state    or None,
        district = args.district or None,
        top_n    = args.top,
    )
    if not results:
        print(f"No results found for '{args.name}'.", file=sys.stderr)
        sys.exit(1)
    _print(results)


def cmd_nearby(args) -> None:
    from bharatpin.geo import find_nearby
    try:
        results = find_nearby(args.pincode, radius_km=args.radius,
                              state=args.state or None)
    except ValueError as e:
        print(f"❌  {e}", file=sys.stderr)
        sys.exit(1)
    if not results:
        print(f"No pincodes found within {args.radius} km of {args.pincode}.")
        return
    print(f"Found {len(results)} pincodes within {args.radius} km:\n")
    _print(results)


def cmd_distance(args) -> None:
    from bharatpin.geo import calculate_distance
    dist = calculate_distance(args.pincode1, args.pincode2)
    if dist is None:
        print("❌  Coordinates unavailable for one or both pincodes.", file=sys.stderr)
        sys.exit(1)
    print(f"{dist} km between {args.pincode1} and {args.pincode2}")


def cmd_validate(args) -> None:
    from bharatpin.address import validate_address
    result = validate_address(
        args.pincode,
        district = args.district or None,
        state    = args.state    or None,
    )
    icon = "✅" if result["valid"] else "❌"
    print(f"{icon}  {result['message']}")
    _print(result)


def cmd_tier(args) -> None:
    from bharatpin.tier import get_city_tier
    try:
        result = get_city_tier(args.pincode)
    except (ValueError, KeyError) as e:
        print(f"❌  {e}", file=sys.stderr)
        sys.exit(1)
    print(f"🏙️  {result['area']} ({result['pincode']}) → {result['label']}")
    _print(result)


def cmd_stats(args) -> None:
    from bharatpin.core import get_stats
    stats = get_stats()
    print("📊  bharatpin dataset statistics\n")
    for k, v in stats.items():
        print(f"  {k:20s}: {v}")


# ── Argument parser ────────────────────────────────────────────────────────────

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog        = "bharatpin",
        description = "🇮🇳  bharatpin — India PIN code intelligence toolkit",
        formatter_class = argparse.RawDescriptionHelpFormatter,
        epilog = """
Examples:
  bharatpin lookup 360001
  bharatpin search rajkot
  bharatpin search mumbai --state Maharashtra
  bharatpin nearby 360001 --radius 25
  bharatpin distance 360001 110001
  bharatpin validate 380001 --state Gujarat --district Ahmedabad
  bharatpin tier 110001
  bharatpin stats
        """,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # lookup
    p = sub.add_parser("lookup", help="Full details for a pincode")
    p.add_argument("pincode", help="6-digit PIN code")
    p.set_defaults(func=cmd_lookup)

    # search
    p = sub.add_parser("search", help="Fuzzy search for an area/city name")
    p.add_argument("name", help="Area or city name to search")
    p.add_argument("--state",    default="", help="Filter by state")
    p.add_argument("--district", default="", help="Filter by district")
    p.add_argument("--top", type=int, default=10, help="Max results (default 10)")
    p.set_defaults(func=cmd_search)

    # nearby
    p = sub.add_parser("nearby", help="Find pincodes within a radius")
    p.add_argument("pincode", help="Centre pincode")
    p.add_argument("--radius", type=float, default=10.0, help="Radius in km (default 10)")
    p.add_argument("--state",  default="", help="Restrict to a state")
    p.set_defaults(func=cmd_nearby)

    # distance
    p = sub.add_parser("distance", help="Distance between two pincodes")
    p.add_argument("pincode1")
    p.add_argument("pincode2")
    p.set_defaults(func=cmd_distance)

    # validate
    p = sub.add_parser("validate", help="Validate a pincode/district/state combination")
    p.add_argument("pincode")
    p.add_argument("--district", default="")
    p.add_argument("--state",    default="")
    p.set_defaults(func=cmd_validate)

    # tier
    p = sub.add_parser("tier", help="City tier (1/2/3) for a pincode")
    p.add_argument("pincode")
    p.set_defaults(func=cmd_tier)

    # stats
    p = sub.add_parser("stats", help="Dataset statistics")
    p.set_defaults(func=cmd_stats)

    return parser


def main() -> None:
    parser = build_parser()
    args   = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
