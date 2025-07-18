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

## Running Tests

Execute the unit tests with:

```bash
pytest -q
```
