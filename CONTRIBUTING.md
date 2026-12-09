# Contributing to Lotify

Reports, documentation fixes and code improvements are welcome.

1. Fork the repository and create a topic branch.
2. Install dependencies in a virtual environment using `pip install -r requirements.txt`.
3. Run `python -m unittest discover -s tests -v`.
4. Open a pull request describing the issue, changes and validation performed.

Use synthetic or anonymized HTML fixtures in tests. Do not include real Telegram tokens, chat IDs, personal information or live requests in automated tests. Keep polling intervals conservative, respect the source website's terms, and avoid bypassing any access restrictions.

Contributions are distributed under the project's MIT license.
