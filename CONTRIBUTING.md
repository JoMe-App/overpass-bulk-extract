# Contributing

Thanks for your interest. This project does one thing: reliable bulk extraction of
OpenStreetMap features through Overpass, and a documented local Overpass setup.
Keeping it small makes it easier to trust and to maintain.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).
For security problems, see [SECURITY.md](SECURITY.md) and do not open a public issue.

## Before you start

- **Bugs:** open an issue with the command or code you ran, the output, your Python
  version, and which Overpass server you used (public mirror or your own).
- **Ideas and larger changes:** open an issue first so we can agree on the approach
  before you spend time on it.
- **In scope:** extraction reliability, truncation handling, reproducibility,
  local-server setup, tests, documentation.
- **Out of scope:** analysis, scoring or visualisation of the extracted data. Those
  belong in tools built on top of this one.

## Development setup

Python 3.10 or newer.

```bash
git clone https://github.com/JoMe-App/overpass-bulk-extract.git
cd overpass-bulk-extract
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

All tests run offline against a fake HTTP session. Please do not add tests that
call a real public Overpass server, since that would put load on a shared service
and make the suite flaky.

## Making a change

1. Fork the repository and create a branch from `main`.
2. Make your change, with a test for any behaviour you add or fix.
3. Run `pytest` and make sure it passes.
4. Update the docs if behaviour changes (`README.md`, `docs/`).
5. Open a pull request. Describe what changed, why, and how you tested it.

Pull requests are reviewed and merged by a maintainer. Please keep each one
focused on a single change.

## Style

- Follow the existing code style. Keep functions small and name things plainly.
- Comments should explain why, not repeat what the code does.
- Failures must be visible. Do not swallow errors, and do not write output that
  could be mistaken for valid data after a failed fetch.
- Keep the runtime dependency list short. Adding a dependency needs a reason in
  the pull request.

## AI-assisted contributions

AI tools are welcome as helpers, but you are responsible for what you submit. Read
and test generated code before you open a pull request, and say so in the pull
request description if a significant part was AI-generated. Do not submit code you
do not understand or cannot license.

## Licence of contributions

This project is licensed under Apache-2.0 (see [LICENSE](LICENSE)). By submitting a
contribution you agree that it is provided under the same licence, as described in
section 5 of that licence. Only submit work you have the right to share.

Data extracted with this tool is OpenStreetMap data under the ODbL. Do not commit
extracts to the repository. See [ATTRIBUTION.md](ATTRIBUTION.md).
