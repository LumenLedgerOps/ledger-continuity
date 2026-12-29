# ledger-continuity

Detect missing ledger ranges, duplicate sequences and broken adjacent parent links in unordered exports. This checks linkage only and does not authenticate hashes.

## Spot a delayed ledger

[Try the interactive demo](https://lumenledgerops.github.io/.github/#demo/ledger-continuity) · [Open issues](https://github.com/LumenLedgerOps/ledger-continuity/issues)

With a 10-second limit, ledger 104 triggers a 16-second alert. Ledger 102 is missing, so the gap is excluded from timing.

Choose **Download JSON** in the demo. From this repository, run the following with the downloaded file in your current directory. This example uses synthetic records and requires only Python 3.11 or newer.

```sh
python3 report.py --max-close-seconds 10 < ledger-continuity-demo.snapshot.json
```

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

## Monitor ledger close intervals

```sh
stellar-ledger-continuity --testnet --max-close-seconds 10 --check
```

Choose a threshold for your own monitoring policy. Ten seconds is an example. The tool sorts by sequence, collapses identical duplicates and ignores intervals across gaps and mismatched parent hashes. It reports the nearest-rank p95 and maximum of positive elapsed times in seconds. Each alert names the later ledger. A non-increasing timestamp triggers an alert. An interval equal to the limit passes.

With both flags, exit status 2 covers continuity failures, timing alerts and samples without a valid interval. Missing or conflicting timestamps return 1. Without the timing flag the original checks remain unchanged. This measures ledger close timestamps, independent of Horizon response latency.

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

## Validate an expected ledger range

Use inclusive `--first-sequence` and `--last-sequence` expectations to detect a missing prefix or suffix even when the exported ledgers form a continuous middle section. The optional `expected_range` report gives compact inclusive ranges for missing boundaries and records outside the expected bounds. `gaps` contains only internal gaps within the expected range. No missing sequence is individually enumerated.

```sh
python3 report.py --first-sequence 100 --last-sequence 105 --check < expected-range.json
```

The synthetic export is internally continuous from 102 through 104, but it is missing 100–101 at the start and 105 at the end. Sequences 99 and 106 are reported as extra. The command still prints the report and exits 2 because `--check` treats missing boundaries and extra records as continuity failures.

```json
{
  "broken": [],
  "duplicates": [],
  "expected_range": {
    "expected_first": 100,
    "expected_last": 105,
    "extra": [
      [99, 99],
      [106, 106]
    ],
    "missing_prefix": [100, 101],
    "missing_suffix": [105, 105]
  },
  "gaps": []
}
```

An empty export reports the expected interval as both a missing prefix and suffix. A singleton whose sequence matches both expectations passes `--check`. Either bound can also be supplied alone; unspecified bounds are `null` in the report. Inverted bounds and non-positive expected sequence numbers are rejected. Without either option, the original output and check behavior are unchanged.

## Verify an operator-supplied checkpoint

Use `--checkpoint SEQUENCE:HASH` to compare one ledger in the export with a sequence and hash obtained from a trusted source. The hash is treated as an opaque string; the tool does not discover checkpoints or cryptographically verify hashes.

```sh
python3 report.py --checkpoint 2:2 --check < workflow.json
```

The workflow export is unordered, but ledger 2 is present with hash `2`, so the checkpoint matches:

```json
{
  "broken": [],
  "checkpoint": {
    "expected_hash": "2",
    "observed_hash": "2",
    "sequence": 2,
    "status": "match"
  },
  "duplicates": [],
  "gaps": []
}
```

A different hash reports `mismatch`; a sequence absent from the export reports `missing` and has a null `observed_hash`. With `--check`, either result exits 2 while still printing JSON. A match does not override existing continuity or timing failures. Invalid checkpoints are rejected before any network request.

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
