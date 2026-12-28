# Contributing to ledger-continuity

## Validate expected ledger range boundaries

A truncated export can contain a perfectly continuous middle section. Add optional inclusive first and last sequence expectations.

Report missing prefixes and suffixes separately from internal gaps. Cover an empty export, a singleton, inverted bounds and extra records. Avoid enumerating every missing sequence. Integrate failures with --check.

Check [open issues](https://github.com/LumenLedgerOps/ledger-continuity/issues) for current work. Other use cases are welcome.

## Reproduce a problem

Run `python3 report.py --check < workflow.json` as a reference. Include your Python version, exact command, expected output and a minimal synthetic response. Keep secrets, customer identifiers and transaction histories out of public reports.

## Check your setup

From a fresh checkout, run these commands before changing code. No network connection or Python packages are needed after cloning.

```sh
git clone https://github.com/LumenLedgerOps/ledger-continuity.git
cd ledger-continuity
python3 -m unittest -v
python3 report.py < example.json
```

[Try the demo](https://lumenledgerops.github.io/.github/#demo/ledger-continuity) and compare it with the [first example in the README](README.md). See [issue #1](https://github.com/LumenLedgerOps/ledger-continuity/issues/1) for the task status and discussion. If you plan to work on it, share your approach there so other contributors can coordinate.

## Submit a change

1. Start from main and create a topic branch.
2. Add a failing example to test_workflows.py. Keep network access out of the test suite.
3. Update `stellar_ledger_continuity.py` and preserve the default JSON format unless a migration is documented.
4. Run `python3 -m unittest -v` and replay both README examples.
5. Explain the user impact in the pull request and include before and after output.

Live Testnet checks are optional. Record the network, observation time and sample size when describing a live result.
