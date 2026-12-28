import argparse
import json
import sys
from urllib.request import urlopen

URL = 'https://horizon-testnet.stellar.org/ledgers?order=desc&limit=100'


def analyze(data):
    rows = data["_embedded"]["records"]
    seen = {}
    duplicates = []
    for row in rows:
        n = int(row['sequence'])
        if n in seen:
            duplicates.append(n)
        seen[n] = row
    gaps, broken = [], []
    ordered = sorted(seen)
    for a, b in zip(ordered, ordered[1:]):
        if b > a + 1:
            gaps.append([a + 1, b - 1])
        elif seen[b]['prev_hash'] != seen[a]['hash']:
            broken.append(b)
    return dict(gaps=gaps, broken=broken, duplicates=duplicates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--testnet", action="store_true")
    args = parser.parse_args()
    try:
        if args.testnet:
            with urlopen(URL, timeout=20) as response:
                data = json.load(response)
        else:
            data = json.load(sys.stdin)
        print(json.dumps(analyze(data), indent=2, sort_keys=True))
    except (OSError, KeyError, ValueError, TypeError, ArithmeticError) as error:
        sys.exit(f"Cannot process Horizon data: {error}")
