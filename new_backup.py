import json
import meraki
import os
import requests

# Use this syntax to set the enviroment variables in Windows PowerShell
# $env:TEMP_API_KEY='API_KEY_GOES_HERE'

OS_API_KEY = os.getenv('TEMP_API_KEY')
BASE_URL = "https://api.meraki.com/api/v1"
CFG_CSV = "config_sections.csv"

def select_prod(ORG_LIST):
    """
    Accepts a list of dictionaries containing org info
    Returns tuple of production organization
    """
    for org in ORG_LIST:
        if org['name'] == 'Signature Performance':
            return (org['name'], org['id'])
    # Throw an error here that we couldn't find the prod org
    

def read_mappings():
    """
    Uses a CSV file to determine what parts of the "config" to collect

    No Parameters
    
    Returns
    -------
        table : list of lists
        2 dimensional array where table[row][column] = value
    """
    mappings = open(CFG_CSV, "r")
    rows = list(mappings)
    table = []
    for i, entry in enumerate(rows):
        table.append(entry.split(","))
    mappings.close()
    return table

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

#print(type(json_response))
#print(json.dumps(json_response, indent=4))

# Flatten the list of net dictionries into a single dict
# The net_id is the new key, value is a list [ name, type ]
net_dict = {}

for net in net_list:
    net_id = net['id']
    # Some legacy networks are combined (i.e.) multiple product types 
    if len(net['productTypes']) > 1:
        net_dict[net_id] = [ net['name'], 'combined' ]
    else:
        net_dict[net_id] = [ net['name'], net['productTypes'][0] ]

table = read_mappings()
url_list = build_urls(table)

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

print(wireless_urls)

for networkId in net_dict:
    url = test_url.replace("networkId", networkId)
    print(url)