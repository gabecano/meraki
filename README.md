# Meraki Automation Tools

This repository contains a collection of scripts that interact with the Cisco Meraki Dashboard API. The utilities can back up and restore network configuration and gather event information from an organization.  Unit tests are provided with `pytest` to validate several helper functions.

## Requirements

* Python 3.10+
* Packages listed in `requirements.txt`

## API Key

Scripts expect a Meraki Dashboard API key.  The helper module `tools/api_v2_common.py` searches for the key in a local `.meraki.env` file or in the `TEMP_API_KEY` environment variable:

```python
try:
    keyfile = open(".meraki.env", "r")
    os_api_key = keyfile.readline().rstrip("\n")
except FileNotFoundError:
    print("Couldn't find local .env file.")
    print("Searching environment variables")
    os_api_key = os.getenv("TEMP_API_KEY")
```

Make sure to **keep this key private** and never commit it to version control.

## Project Structure

- `backup_cfg.py` – build lists of API endpoints and save configuration JSON files.
- `restore_cfg.py` – read configuration files created by `backup_cfg.py` and push them back to the API.
- `event_collector.py` – gather DHCP lease events for client devices and generate simple access reports.
- `tools/` – helper modules used by the scripts.
- `config_sections.csv` – mapping of API resources to fetch during a backup. Each row
  contains comma-separated URL fragments that form an API endpoint. For example,

  ```text
  networks,networkId,wireless,ssids,number,firewall,l7FirewallRules
  ```

  becomes `https://api.meraki.com/api/v1/networks/<networkId>/wireless/ssids/<number>/firewall/l7FirewallRules`.
  Add additional rows following this pattern to collect more configuration sections.
- `tests/` – unit tests executed with `pytest`.

## Version Control Notes

- Windows batch scripts (for example, `.bat` and `.cmd` files) are ignored by default
  to keep local automation helpers from being accidentally committed.  Commit them
  explicitly if a shared script should live in the repository.
- The ignore rules focus on transient artifacts like logs, compiled Python files, and
  local environment data so helper scripts and other reusable resources remain
  available in the repository.

## Running the Tools

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Provide your API key via `.meraki.env` or the `TEMP_API_KEY` environment variable.
3. Execute the desired script, for example:
   ```bash
   python backup_cfg.py
   ```

## Code Style and Automation

Formatting and linting settings live in `pyproject.toml`.  The configuration pins
Black to 88-character lines, targets Python 3.10, and limits automatic formatting
to the main scripts plus the `tools/` and `tests/` packages.  Isort and Flake8
read from the same file so import sorting and linting rules stay consistent
across the project.

Install the development tooling (linting, formatting, test helpers) with:

```bash
pip install -r requirements-dev.txt
```

Developers can enable the shared tooling with [pre-commit](https://pre-commit.com/):

```bash
pip install pre-commit
pre-commit install
```

The repository includes a `.pre-commit-config.yaml` that runs Black, Isort,
Flake8, Bandit, and a local Semgrep ruleset using the centralized
configuration. Run the hooks manually before pushing changes with:

```bash
pre-commit run --all-files
```

## Security Scanning

Run security checks against the main scripts and helper modules with:

```bash
bandit -r backup_cfg.py event_collector.py fw_rule_export.py switch_port_utilization.py tools
semgrep --config .semgrep/security.yml --error .
```

The Semgrep configuration is stored in `.semgrep/security.yml` and intentionally
focuses on baseline high-risk Python patterns (for example `eval`/`exec`, unsafe
deserialization, and `subprocess` with `shell=True`).

## Filtering Firewall Rules

The `fw_rule_export.py` script can collect firewall rules for all networks in an
organization and write them to an Excel workbook.  It now supports optional
filtering using the helpers from `tools/fw_filter.py`.

Provide a file of search terms with one IP address/network or substring per
line and pass it via the `--terms` argument.  Matching rules along with any
referenced policy objects and groups will be exported to JSON on stdout or to a
file when `--output` is specified.  Use `--networks` or `--rule-types` to scope
the rules before matching.

If `--output` ends with `.json` or `.csv`, the filtered data is also written to
that file.  Supplying a path ending in `.xlsx` overrides the timestamped
default and saves the Excel workbook to the provided filename instead.

Example:

```bash
python fw_rule_export.py \
    --terms search_terms.txt \
    --output results.json \
    --networks N_123 N_456 \
    --rule-types appliance wireless
```

## Identifying Unused Switch Ports

Use `switch_port_utilization.py` to find switch ports with minimal traffic over a
time period. Provide the network by friendly name and optionally scan a single
switch or all switches in that network.

Example:

```bash
python switch_port_utilization.py \
    --network \"Branch Office\" \
    --device \"Switch-01\" \
    --timespan-days 30 \
    --usage-threshold-kb 1024
```

## Running Tests

Execute the unit tests with:

```bash
pytest -q
```

Recommended local validation order:

1. Format and lint: `pre-commit run --all-files`
2. Unit tests: `pytest -q`
3. Security scans: run the Bandit and Semgrep commands above
