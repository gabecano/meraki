import os
import requests
import time

OS_CWD = os.getcwd()
CFG_CSV = "config_sections.csv"
BASE_URL = "https://api.meraki.com/api/v1"
ORG_URL = BASE_URL + "/organizations"


def build_net_dict(NET_LIST):
    """
    Flatten the list of net dictionaries into a single dictionary
    The net_id is the new key, value is more dictionaries
    { EX_NET_ID :
        {'name': 'EXAMPLE_NETWORK', 'type': [appliance, switch]},
    }
    """
    net_dict = {}

    for net in NET_LIST:
        net_id = net["id"]
        net_type = []
        # Only SPColo MDC - VPN has multiple types.
        for i in range(len(net["productTypes"])):
            net_type.append(net["productTypes"][i])
        net_dict[net_id] = {"name": net["name"]}
        net_dict[net_id]["type"] = net_type
    return net_dict


def build_net_urls(NET_DICT, URL):
    """
    NET_DICT: {'net_id': ...}
    URL: base URL string to modify
    Returns
    URL_DICT: dict of URL string for API with NET_ID place holder
        { 'net_id' : 'net_url' }
    """
    url_dict = {}
    print("Creating URL endpoints...")
    for net_id in NET_DICT:
        url_dict[net_id] = URL.replace("NET_ID", net_id)
    return url_dict


def get_api_key():
    try:
        keyfile = open(".meraki.env", "r")
        # API key needs to be at top of file, pure hex value
        os_api_key = keyfile.readline().rstrip("\n")
    except FileNotFoundError:
        # Use this syntax to set the enviroment variables in Windows PowerShell
        # $env:TEMP_API_KEY='API_KEY_GOES_HERE'
        print("Couldn't find local .env file.")
        print("Searching environment variables")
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
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": OS_API_KEY,
    }
    response = requests.request("GET", URL, headers=headers, data=PAYLOAD)
    json_resp = response.json()
    return json_resp


def get_filepath(FOLDER, FILENAME):
    """
    Generates file and directory structure
    Parameters:
        FOLDER: string of network type(appliance, switch, etc)
        FILENAME: string of name, may include spaces etc
    Returns:
        file_path: OS specific full file path with extension
    """
    folder_path = os.path.join(OS_CWD, FOLDER, FILENAME)

    # Create the folder structure if needed
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    # Construct the specific filename, suffix and location
    filename = time.strftime("%Y%m%d_%H%M%S") + ".json"
    file_path = os.path.join(folder_path, filename)
    return file_path


def process_org(ORG_INFO):
    """
    ORG_INFO: Tuple of (org_name, org_id)
    Parse and extract list of networks.
    Store
    RETURNS: list of networks in a config file
    """
    org_url = ORG_URL + "/" + ORG_INFO[1] + "/networks"
    net_list = get_api(org_url)
    return net_list


def post_api(URL, PAYLOAD=None):
    """
    Parameters
        URL string corresponding to API resource
        Payload: optional for GET, but required for PUT and POST
    Returns
        json response from API in a dictionary
    """
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": OS_API_KEY,
    }
    response = requests.request("POST", URL, headers=headers, data=PAYLOAD)
    json_resp = response.json()
    return json_resp


def put_api(URL, PAYLOAD=None):
    """
    Parameters
        URL string corresponding to API resource
        Payload: optional for GET, but required for PUT and POST
    Returns
        json response from API in a dictionary
    """
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": OS_API_KEY,
    }
    response = requests.request("PUT", URL, headers=headers, data=PAYLOAD)
    json_resp = response.json()
    return json_resp


def read_mappings():
    """
    Uses a CSV file to determine what parts of the "config" to collect
    Returns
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


def select_org(ORG_DATA):
    """
    ORG_DATA: List of dictionaries from API call
    Returns:
    ORG_INFO: User selected org as tuple(org name, org id)
    """
    selected_org = None
    org_dict = {}
    # ORG DATA is a list when successful, dict otherwise
    if isinstance(ORG_DATA, dict):
        print(ORG_DATA)
        quit()

    # Most Users only have one Organization
    if len(ORG_DATA) == 1:
        org_name = ORG_DATA[0]["name"]
        org_id = ORG_DATA[0]["id"]
        print("Choosing only available org:", org_name)
        return (org_name, org_id)

    print("Available organizations:")
    for org in ORG_DATA:
        print(org["name"])
        org_dict[org["name"]] = org["id"]

    while selected_org not in org_dict:
        selected_org = input("Type name of organization:")

    print("Selected organization", selected_org)
    print("Org ID is", org_dict[selected_org])
    # Pluck selection out and return as tuple
    return (selected_org, org_dict[selected_org])


OS_API_KEY = get_api_key()
