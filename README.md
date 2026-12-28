# ledger-continuity

Detect missing ledger ranges, duplicate sequences and broken adjacent parent links in unordered exports. This checks linkage only and does not authenticate hashes.

## Run

Use Python 3.11 or newer. No installation or keys are needed.

```sh
python3 report.py < example.json
python3 report.py --testnet
python3 -m unittest
```

The live command reads a single response from [ledgers](https://horizon-testnet.stellar.org/ledgers?order=desc&limit=100).
For offline analysis pipe a Horizon JSON response into standard input.
Use a single network and avoid overlapping records. No pagination or deduplication is performed.

## Example output

```json
{
  "gaps": [
    [
      3,
      4
    ]
  ],
  "broken": [
    2
  ],
  "duplicates": [
    2
  ]
}
```

## Contributing

Include a minimal synthetic Horizon fixture and a regression test with each behavior change.
Keep tests offline and avoid including private customer data.

Licensed under Apache-2.0.
