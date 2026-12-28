# ledger-continuity

Detect missing ledger ranges, duplicate sequences and broken adjacent parent links in unordered exports. This checks linkage only and does not authenticate hashes.

## Install the preview

From a source checkout on Python 3.11 or newer, run these commands in a virtual environment. The installed command has no runtime dependencies beyond Python.

```sh
python -m pip install .
stellar-ledger-continuity --version
stellar-ledger-continuity --testnet --save-input testnet.snapshot.json > first.json
stellar-ledger-continuity < testnet.snapshot.json > replay.json
diff -u first.json replay.json
```

The last command should produce no differences. Use a fresh filename for each capture. The CLI refuses to replace an existing snapshot. A snapshot contains the input to the analysis, including any identifiers in the response. Keep it private when processing customer data.

Use `--mainnet` for read-only access to the public Stellar network. Without a network option the command reads stdin. Snapshots do not record the network, so keep the network name in your filename.

## Python integration

```python
import json
from pathlib import Path
from stellar_ledger_continuity import analyze

snapshot = json.loads(Path("testnet.snapshot.json").read_text())
print(analyze(snapshot))
```

## Try it offline

Use Python 3.11 or newer with the standard library. Run from the repository root. The sample identifiers are synthetic.

```sh
python3 report.py < example.json
```

```json
{
  "broken": [
    2
  ],
  "duplicates": [
    2
  ],
  "gaps": [
    [
      3,
      4
    ]
  ]
}
```

## Reject conflicting ledgers and gate imports on continuity

```sh
python3 report.py --check < workflow.json
```

The workflow fixture arrives out of order. Sorting by sequence reveals a continuous chain from 1 to 3. Run the same command with example.json to see missing ledgers 3 through 4, a bad parent at 2 and a repeated 2.

```json
{
  "broken": [],
  "duplicates": [],
  "gaps": []
}
```

Gaps are inclusive. Broken lists the child sequence of each adjacent mismatch. Conflicting hashes or parents for a sequence make the input invalid. Check mode exits 2 for empty data, duplicates, gaps or broken links. Only internal gaps are detectable. A linked chain alone cannot prove authenticity.

## Read Stellar Testnet

```sh
python3 report.py --testnet --pages 2
```

[Inspect the raw Horizon response](https://horizon-testnet.stellar.org/ledgers?order=desc&limit=100). The offline command expects the same JSON structure. Save the raw response to replay an observation later. Report output has a different structure.

Live reads default to one page. Use `--pages N` with either network for 1 to 20 pages, each containing up to 100 rows. The last paging token selects the next page. An empty page stops the scan. Pages can change during collection.

The CLI writes JSON to stdout. Input and network errors return status 1 with a diagnostic on stderr. Invalid command options return status 2. The tool reads public data and never needs a wallet or signing key.

## Development

Run `python3 -m unittest -v` for the offline suite. See [contributing](CONTRIBUTING.md) for a project idea and how to report an unexpected result.

Licensed under [Apache-2.0](LICENSE).
