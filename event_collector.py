from tools import excelhelper
from tools import api_v1_common as av1c
import requests

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
filename = "SAMPLE_EVENTS"
client_db = {}

# Collect network information from orgs
my_orgs = av1c.get_api(av1c.ORG_URL)
org_info = av1c.select_org(my_orgs)
net_info = av1c.process_org(org_info)
net_dict = av1c.build_net_dict(net_info)

# (Dis)Association is noise
# WPA Authentication seems relevant
# https://developer.cisco.com/meraki/api-v1/get-network-events/
old_url_filter = (
    BASE_URL
    + "/networks/NET_ID/events?"
    + "productType=wireless&"  # needed for combined networks
    + "includedEventTypes[]=wpa_auth&"
    + "includedEventTypes[]=splash_auth&"
    + "perPage=500"
)

url_filter = (
    BASE_URL
    + "/networks/NET_ID/"
    + "splashLoginAttempts"
    + "?timespan=5184000"
)


# Will need to cross reference this with username from Network Wide info
def build_net_urls(NET_DICT, URL):
    """
    NET_DICT: {'net_id': ...}
    URL_FILTER: string with NET_ID place holder

    Take the output of NET_DICT and splice into API URLs
    Returns
        { net_id : net_url }
    """
    url_dict = {}

    for net_id in net_dict:
        # print("Creating URLs for", net_dict[net_id]["name"])
        url_dict[net_id] = URL.replace("NET_ID", net_id)

    return url_dict


# {client_des: ["Network", "Username"]}
def build_user_db(CLIENT_DB):
    """
    CLIENT_BD: dictionary of client from APs
    """


def combined_network(NET_ID, NET_DICT):
    """
    Accept a network ID
    Check NET_DICT to see if it has multiple network types.
    Relies on NET_DICT
    """
    print(NET_DICT[NET_ID]["type"])


def process_net_logins(DATA, NET_NAME):
    """
    Take event data and output it to excel
    RETURNS: CLIENT_DB {client_des: {'network':....} }
    """
    # Data processing
    for entry in DATA:
        login = entry["login"]
        if login not in client_db.keys():
            # First time seeing user
            client_db[login] = {'network': NET_NAME }
            client_db[login]['access_dates'] = []
        ssid_name = entry["ssid"]
        if ssid_name not in client_db[login]:
            client_db[login]['ssid'] = ssid_name
        timestamp = entry["loginAt"]
        # Process timestamp YYYY-MM-DD
        date = timestamp[:10]
        # No logic to catch users working overnight
        if date not in client_db[login]['access_dates']:
            client_db[login]['access_dates'].append(date)

    return client_db


def query_urls(URL_DICT):
    """
    Take a list of URLS and hit the API for data
    URL_DICT: { NET_ID: URL_STRING }
    Returns
    EVENT_DB: { NET_ID: API_DATA_FROM_LOGS }
    """
    event_db = {}
    for net_id in URL_DICT:
        url = URL_DICT[net_id]
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Cisco-Meraki-API-Key": OS_API_KEY,
        }
        response = requests.request("GET", url, headers=headers, data=None)
        data = response.json()
        event_db[net_id] = data
    return event_db

# Check if networks in the org are combined

print("Creating URL endpoints")
url_dict = build_net_urls(net_dict, url_filter)

print("Gathering data from API")
event_db = query_urls(url_dict)

# Process clients by networks
for net_id in event_db:
    client_db = {}
    net_name = net_dict[net_id]["name"]
    print("Processing Network", net_name)
    client_db = process_net_logins(event_db[net_id], net_name)
    header = ["Client Name", "Days Used", "SSID Name"]
    sheet = net_name
    row_index = 1
    excelhelper.write_row(header, sheet, filename, row_index)
    for client in client_db:
        row_index += 1
        # Initialize list with client name
        new_row = [client]
        login_count = len(client_db[client]['access_dates'])
        new_row.append(login_count)
        new_row.append(client_db[client]['ssid'])
        excelhelper.write_row(new_row, sheet, filename, row_index)
