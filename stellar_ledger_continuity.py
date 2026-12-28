"""Detect missing ledger ranges, duplicate sequences and broken adjacent parent links in unordered exports."""

import argparse
import itertools
import json
import sys
from urllib.parse import urlencode
from urllib.request import urlopen

URL = "https://horizon-testnet.stellar.org/ledgers?order=desc&limit=100"


def records(data):
    rows = data["_embedded"]["records"]
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise ValueError("expected an array of Horizon records")
    return rows


def fetch_pages(count, fetch, endpoint=URL):
    combined = []
    cursors = set()
    url = endpoint
    for index in range(count):
        batch = records(fetch(url))
        if not batch:
            break
        combined.extend(batch)
        if index + 1 < count:
            cursor = batch[-1]["paging_token"]
            if not cursor or cursor in cursors:
                raise ValueError("missing or stalled Horizon cursor")
            cursors.add(cursor)
            url = endpoint + "&" + urlencode({"cursor": cursor})
    return {"_embedded": {"records": combined}}


def natural(value):
    if (
        type(value) not in (str, int)
        or not str(value).isascii()
        or not str(value).isdigit()
    ):
        raise ValueError("expected a non-negative integer")
    return int(value)


def analyze(data):
    rows = records(data)
    seen = {}
    duplicates = []
    for row in rows:
        n = natural(row["sequence"])
        if not n or not all(
            isinstance(row[k], str) and row[k] for k in ("hash", "prev_hash")
        ):
            raise ValueError("invalid ledger identity")
        if n in seen:
            if any(row[k] != seen[n][k] for k in ("hash", "prev_hash")):
                raise ValueError(f"conflicting ledger {n}")
            duplicates.append(n)
        seen[n] = row
    gaps, broken = [], []
    ordered = sorted(seen)
    for a, b in itertools.pairwise(ordered):
        if b > a + 1:
            gaps.append([a + 1, b - 1])
        elif seen[b]["prev_hash"] != seen[a]["hash"]:
            broken.append(b)
    return {"gaps": gaps, "broken": broken, "duplicates": sorted(duplicates)}


def fetch(url):
    with urlopen(url, timeout=20) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="%(prog)s 0.1.0")
    parser.add_argument(
        "--save-input", metavar="PATH", help="write replayable input JSON to a new file"
    )
    network = parser.add_mutually_exclusive_group()
    network.add_argument(
        "--mainnet",
        action="store_true",
        help="read public Stellar network data via Horizon",
    )
    network.add_argument(
        "--testnet",
        action="store_true",
        help="read from Stellar Testnet instead of stdin",
    )
    parser.add_argument(
        "--check", action="store_true", help="exit 2 on anomalies or an empty export"
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=None,
        help="fetch 1 to 20 Horizon pages of up to 100 records each",
    )
    args = parser.parse_args()
    if args.pages is not None and (
        not (args.testnet or args.mainnet) or not 1 <= args.pages <= 20
    ):
        parser.error("--pages requires --testnet or --mainnet and a value from 1 to 20")
    try:
        endpoint = (
            URL.replace("horizon-testnet.stellar.org", "horizon.stellar.org")
            if args.mainnet
            else URL
        )
        data = (
            fetch_pages(args.pages or 1, fetch, endpoint)
            if args.testnet or args.mainnet
            else json.load(sys.stdin)
        )
        result = analyze(data)
        failed = args.check and (not records(data) or any(result.values()))
        output = json.dumps(result, indent=2, sort_keys=True)
        if args.save_input:
            with open(args.save_input, "x", encoding="utf-8") as stream:
                json.dump(data, stream)
                stream.write("\n")
        print(output)
        return 2 if failed else 0
    except (OSError, KeyError, ValueError, TypeError, ArithmeticError) as error:
        print(f"Cannot process Horizon data: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
