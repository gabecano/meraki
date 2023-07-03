import os
import requests

CFG_CSV = "config_sections.csv"
BASE_URL = "https://api.meraki.com/api/v1"


def get_api_key():
    try:
        keyfile = open(".meraki.env", "r")
        # API key needs to be at top of file, pure hex value
        os_api_key = keyfile.readline().rstrip("\n")
    except FileNotFoundError:
        # Use this syntax to set the enviroment variables in Windows PowerShell
        # $env:TEMP_API_KEY='API_KEY_GOES_HERE'
        os_api_key = os.getenv("TEMP_API_KEY")
    finally:
        return os_api_key


def get_api(URL, PAYLOAD=None):
    """
    Parameters
        URL string corresponding to API resource
        Payload: optional for GET, but required for PUT

    Returns
        json response from API in a dictionary
    """
    # have some try logic here?
    payload = PAYLOAD

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": OS_API_KEY,
    }

    response = requests.request("GET", URL, headers=headers, data=payload)
    json_resp = response.json()
    return json_resp


def put_api(URL, PAYLOAD=None):
    """
    Parameters
        URL string corresponding to API resource
        Payload: optional for GET, but required for PUT

    Returns
        json response from API in a dictionary
    """
    # have some try logic here?
    payload = PAYLOAD

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": OS_API_KEY,
    }

    response = requests.request("PUT", URL, headers=headers, data=payload)
    json_resp = response.json()
    return json_resp


def read_mappings():
    """
    Uses a CSV file to determine what parts of the "config" to collect

    Returns
    -------
        table : list(rows) of lists(columns)
        each row is a URL endpoint, column is the URL parts
    """
    mappings = open(CFG_CSV, "r")
    rows = list(mappings)
    table = []
    for i, entry in enumerate(rows):
        table.append(entry.split(","))
    mappings.close()
    return table


OS_API_KEY = get_api_key()
