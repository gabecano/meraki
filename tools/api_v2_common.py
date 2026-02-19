import os
import time

import requests

OS_CWD = os.getcwd()
CFG_CSV = "config_sections.csv"
REQUEST_TIMEOUT = 30
BASE_URL = "https://api.meraki.com/api/v1"
L3_URL = "/networks/networkId/appliance/firewall/l3FirewallRules"
SWITCH_ACL_URL = "/networks/networkId/switch/accessControlLists"
WIRELESS_SSID_URL = "/networks/networkId/wireless/ssids"
WIRELESS_L3_URL = "/networks/networkId/wireless/ssids/number/firewall/l3FirewallRules"
OBJ_URL = "/organizations/orgId/policyObjects"
GRP_URL = "/organizations/orgId/policyObjects/groups"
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
        # Some networks are combined
        for i in range(len(net["productTypes"])):
            net_type.append(net["productTypes"][i])
        net_dict[net_id] = {"name": net["name"]}
        net_dict[net_id]["type"] = net_type
    return net_dict


def build_obj_hash(ORG_INFO):
    """Takes ORG_INFO and pulls policy objects and groups
    Returns object hash as dict needed by xlate ruleset"""
    policy_hash = {}
    obj_hash = {}
    grp_hash = {}
    org_id = ORG_INFO[1]
    new_url = OBJ_URL.replace("orgId", org_id)
    objs = get_api(BASE_URL + new_url)
    new_url = GRP_URL.replace("orgId", org_id)
    grps = get_api(BASE_URL + new_url)
    for x in objs:
        obj_id = "OBJ(" + x["id"] + ")"
        obj_name = x["name"]
        obj_val = x["cidr"]
        obj_hash[obj_id] = [obj_name, obj_val]
    for x in grps:
        grp_id = "GRP(" + x["id"] + ")"
        grp_name = x["name"]
        grp_objs = x["objectIds"]
        grp_hash[grp_id] = [grp_name, grp_objs]
    policy_hash["objects"] = obj_hash
    policy_hash["groups"] = grp_hash
    return policy_hash


def get_api_key(require_key=True):
    os_api_key = None
    try:
        with open(".meraki.env", "r", encoding="utf-8") as keyfile:
            # API key needs to be at top of file, pure hex value
            os_api_key = keyfile.readline().rstrip("\n")
    except FileNotFoundError:
        # Use this syntax to set the enviroment variables in Windows PowerShell
        # $env:TEMP_API_KEY='API_KEY_GOES_HERE'
        print("Couldn't find local .env file.")
        print("Searching environment variables")
        os_api_key = os.getenv("TEMP_API_KEY")

    if os_api_key:
        return os_api_key

    if require_key:
        raise ValueError(
            "Meraki API key not found. Set TEMP_API_KEY or provide .meraki.env"
        )

    return None


def require_api_key():
    """Return API key and raise only when a request path needs it."""
    return OS_API_KEY or get_api_key()


def get_api(URL, PAYLOAD=None):
    """Parameters
        URL string corresponding to API resource
        Payload: optional for GET, but required for PUT
    RETURNS
        json response from API in a dictionary"""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": require_api_key(),
    }
    response = requests.request(
        "GET", URL, headers=headers, data=PAYLOAD, timeout=REQUEST_TIMEOUT
    )
    # Need error checking here
    json_resp = response.json()
    return json_resp


def get_filepath(FOLDER, FILENAME, EXT):
    """Generates file and directory structure
    Parameters:
        FOLDER: string of network type(appliance, switch, etc)
        FILENAME: string of name, may include spaces etc
        EXT: string of desired file extension
    RETURNS:
        file_path: OS specific full file path with extension"""
    folder_path = os.path.join(OS_CWD, FOLDER, FILENAME)

    # Create the folder structure if needed
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    # Construct the specific filename, suffix and location
    filename = time.strftime("%Y%m%d_%H%M%S") + EXT
    file_path = os.path.join(folder_path, filename)
    return file_path


def get_org_nets(ORG_INFO):
    """ORG_INFO: Tuple of (org_name, org_id)
    Parse and extract list of networks.
    RETURNS: list of networks in a config file"""
    org_net_url = ORG_URL + "/" + ORG_INFO[1] + "/networks"
    net_list = get_api(org_net_url)
    return net_list


def get_ruleset_l3(NET_ID):
    """Gathers ruleset JSON object and returns it for a NET_ID"""
    new_url = L3_URL.replace("networkId", NET_ID)
    ruleset = get_api(BASE_URL + new_url)
    return ruleset


def get_switch_acls(NET_ID):
    """Return switch access control lists for a network"""
    new_url = SWITCH_ACL_URL.replace("networkId", NET_ID)
    return get_api(BASE_URL + new_url)


def get_wireless_ssids(NET_ID):
    """Return all SSIDs for a wireless network"""
    new_url = WIRELESS_SSID_URL.replace("networkId", NET_ID)
    return get_api(BASE_URL + new_url)


def get_wireless_ruleset(NET_ID, SSID):
    """Return the L3 firewall ruleset for a specific SSID"""
    new_url = WIRELESS_L3_URL.replace("networkId", NET_ID).replace("number", str(SSID))
    return get_api(BASE_URL + new_url)


def post_api(URL, PAYLOAD=None):
    """URL: string corresponding to API resource
    PAYLOAD: optional for GET, but required for PUT and POST
    RETURNS
        json response from API in a dictionary"""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": require_api_key(),
    }
    response = requests.request(
        "POST", URL, headers=headers, data=PAYLOAD, timeout=REQUEST_TIMEOUT
    )
    json_resp = response.json()
    return json_resp


def put_api(URL, PAYLOAD=None):
    """Parameters
    URL: string corresponding to API resource
    PAYLOAD: optional for GET, but required for PUT and POST
    RETURNS:
        json response from API in a dictionary"""
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": require_api_key(),
    }
    response = requests.request(
        "PUT", URL, headers=headers, data=PAYLOAD, timeout=REQUEST_TIMEOUT
    )
    json_resp = response.json()
    return json_resp


def read_mappings():
    """Uses a CSV file to determine what parts of the "config" to collect
    RETURNS:
        table : list(rows) of lists(columns)
        each row is a URL endpoint, column is the URL parts"""
    with open(CFG_CSV, "r", encoding="utf-8") as mappings:
        rows = list(mappings)
    table = []
    for i, entry in enumerate(rows):
        table.append(entry.split(","))
    return table


def select_org(ORG_DATA):
    """ORG_DATA: List of dictionaries from API call
    RETURNS: User selected org as tuple(org name, org id)"""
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


def xlate_entry(FIELD, POLICY_HASH):
    """Accepts an firewall rule field as a list
    Translate with policy_hash and returns human friendly list"""
    hr_field = []
    for x in FIELD:
        try:
            hr_field.append(POLICY_HASH["objects"][x][0])
        except KeyError:
            try:
                hr_field.append(POLICY_HASH["groups"][x][0])
            except KeyError:
                hr_field.append(x)
    return hr_field


def xlate_ruleset(RULESET, ORG_INFO):
    """Accepts Meraki Ruleset @ L3_URL as dict
    Returns rulset with OBJs and GRPs substituted as list
    Not one for one compatible with orginal ruleset"""
    policy_hash = build_obj_hash(ORG_INFO)
    new_ruleset = {}
    new_ruleset["rules"] = []
    for entry in RULESET["rules"]:
        # Assume multiple objects in field
        src = entry["srcCidr"].split(",")
        dst = entry["destCidr"].split(",")
        entry["srcCidr"] = xlate_entry(src, policy_hash)
        entry["destCidr"] = xlate_entry(dst, policy_hash)
        new_ruleset["rules"].append(entry)
    return new_ruleset


def xlate_wireless_ruleset(RULESET, ORG_INFO):
    """Translate SSID firewall rules for human readability.

    Wireless rules may use plural keys like ``srcCidrs`` or ``destCidrs``
    that contain lists of objects or CIDRs.  This helper normalizes those
    fields, performs policy object translation and returns a structure
    compatible with :func:`process_ruleset`.
    """
    policy_hash = build_obj_hash(ORG_INFO)
    new_ruleset = {"rules": []}

    for entry in RULESET.get("rules", []):
        src_raw = entry.get("srcCidr") or entry.get("srcCidrs", "")
        dst_raw = entry.get("destCidr") or entry.get("destCidrs", "")

        src_list = []
        if isinstance(src_raw, list):
            for item in src_raw:
                src_list.extend(str(item).split(","))
        else:
            src_list = str(src_raw).split(",") if src_raw else []

        dst_list = []
        if isinstance(dst_raw, list):
            for item in dst_raw:
                dst_list.extend(str(item).split(","))
        else:
            dst_list = str(dst_raw).split(",") if dst_raw else []

        entry["srcCidr"] = xlate_entry(src_list, policy_hash)
        entry["destCidr"] = xlate_entry(dst_list, policy_hash)
        new_ruleset["rules"].append(entry)

    return new_ruleset


OS_API_KEY = get_api_key(require_key=False)
