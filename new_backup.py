import json
import meraki
import os
import requests

# Use this syntax to set the enviroment variables in Windows PowerShell
# $env:TEMP_API_KEY='API_KEY_GOES_HERE'

OS_API_KEY = os.getenv('TEMP_API_KEY')
BASE_URL = "https://api.meraki.com/api/v1"
CFG_CSV = "config_sections.csv"
CFG_JSON = "netconfig.json"


def build_urls(TABLE):
    """
    Receive a list of lists.  From this, construct all the URLs that will be accessed.
    Will need to be updated as the API evolves.
    Opportunity for async, multithreading here
    """
    url_list = []
    for urn_parts in TABLE:
        url_candidate = BASE_URL
        # urn parts lists are variable length    
        for urn_str in urn_parts:
            url_candidate += '/' + urn_str

        url = url_candidate.rstrip()
        url_list.append(url)
    
    return url_list


def build_net_dict(NET_LIST):
    """
    Flatten the list of net dictionaries into a single dictionary
    The net_id is the new key, value is a list [ name, type1, type2, ... ]
    Sort the dictionary based on the network types
    """
    net_dict = {}

    for net in NET_LIST:
        net_id = net['id']
        net_val = [net['name']]
        # Only SPColo MDC - VPN has multiple types. 
        for i in range(len(net['productTypes'])):
            net_val.append(net['productTypes'][i])
        net_dict[net_id] = net_val
    return net_dict


def read_mappings():
    """
    Uses a CSV file to determine what parts of the "config" to collect

    No Parameters
    
    Returns
    -------
        table : list of lists
        each row is a URL endpoint, separated into columns for the directory/folders
    """
    mappings = open(CFG_CSV, "r")
    rows = list(mappings)
    table = []
    for i, entry in enumerate(rows):
        table.append(entry.split(","))
    mappings.close()
    return table


def select_prod(ORG_LIST):
    """
    Accepts a list of dictionaries containing org info
    Returns tuple of production organization
    """
    for org in ORG_LIST:
        if org['name'] == 'Signature Performance':
            return (org['name'], org['id'])
    # Throw an error here that we couldn't find the prod org

def call_api(URL):
    """
    Call API at URL and return data in JSON -> dictionary
    """
    #have some try logic here?
    payload = None

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": OS_API_KEY
    }

    response = requests.request('GET', URL, headers=headers, data = payload)
    json_resp = response.json()
    return json_resp
    

dashboard = meraki.DashboardAPI(OS_API_KEY)

# Returns JSON payload and outputs some HTTPS status codes
my_orgs = dashboard.organizations.getOrganizations()

org_tup = select_prod(my_orgs)
org_id = org_tup[1]

url = f"https://api.meraki.com/api/v1/organizations/{org_id}/networks"

payload = None

headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Cisco-Meraki-API-Key": OS_API_KEY
}

response = requests.request('GET', url, headers=headers, data = payload)
net_list = response.json()
net_dict = build_net_dict(net_list)

# Load user selected configuration sections and convert to API URL
table = read_mappings()
url_list = build_urls(table)

# Sort URL based on device type
appliance_urls = []
switch_urls = []
wireless_urls = []

for url in url_list:
    if "appliance" in url:
        appliance_urls.append(url)
    if "switch" in url:
        switch_urls.append(url)
    if "wireless" in url:
        wireless_urls.append(url)

# Run API calls type for network type
for net_id in net_dict:
    # Breaks if network has more than one type
    net_type = net_dict[net_id][1]
    # Organize by something other than net_id?    
    if net_type == 'appliance':
        # Remove line below to process all networks
        if net_id == 'L_664280945037176916':
            for url in appliance_urls:
                new_url = url.replace("networkId", net_id)
                print("collecting data for", net_id, "at", new_url) 
                data = call_api(new_url)
                net_dict[net_id].append(data)
    #Start here for next network type
    with open(CFG_JSON, "w", encoding='utf-8') as jf:
        json.dump(net_dict, jf, ensure_ascii=False, indent=4)
