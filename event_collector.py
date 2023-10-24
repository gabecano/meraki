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


def process_net_logins(DATA, SHEET):
    """
    Take event data and output it to excel
    RETURNS: CLIENT_DB {client_des: []}
    """
    table = []
    row_index = 1
    header = ["Timestamp", "Login", "Event", "SSID Name"]
    excelhelper.write_row(header, SHEET, filename, row_index)
    table.append(header)

    # Data processing
    for entry in DATA:
        login = entry["login"]
        if login not in client_db.keys():
            client_db[login] = []
        ssid_name = entry["ssid"]
        if ssid_name not in client_db[login]:
            client_db[login].append(ssid_name)
        result = entry["authorization"]
        timestamp = entry["loginAt"]
        # Process timestamp YYYY-MM-DD
        date = timestamp[:10]
        # No logic to catch users working overnight
        if date not in client_db[login]:
            client_db[login].append(date)
        new_row = [timestamp, login, result, ssid_name]
        table.append(new_row)
        # For debugging
        # if row_index == 1:
        # print(json.dumps(entry, indent=4))
        row_index += 1
        excelhelper.write_row(new_row, SHEET, filename, row_index)

    # Created from Event Log.
    # Search for rogue users?
    # write_mappings(table, "local_ver.csv")
    return client_db


def query_urls(URL_DICT):
    """
    Take a list of URLS and hit the API for data
    """
    event_db = {}
    for net_id in URL_DICT:
        url = URL_DICT[net_id]
        # print("Processing", url)
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Cisco-Meraki-API-Key": OS_API_KEY,
        }

        response = requests.request("GET", url, headers=headers, data=None)
        # for Debugging
        # json_resp = json.dumps(response.json(), indent=4)
        data = response.json()
        event_db[net_id] = data
    return event_db


def write_mappings(table, filename):
    """
    Parameters
    ----------
    table : list of lists
        2 dimensional array where table[row][column] = value
    filename : string
        name of the csv file with assignments

    Returns nothing
    """
    outfile = open(filename, "w")
    row_string = ""
    for row in table:
        for cell in row:
            row_string += cell + ","
        row_string += "\n"
    outfile.write(row_string)
    outfile.close()


# Debug network info collection
# Check if networks in the org are combined

print("Creating URL endpoints")
url_list = build_net_urls(net_dict, url_filter)

print("Gathering data from API")
event_db = query_urls(url_list)

for net_id in event_db:
    net_name = net_dict[net_id]["name"]
    print("Processing Network", net_name)
    print("Saving Data to Excel")
    client_db = process_net_logins(event_db[net_id], net_name)

header = ["Client Name", "Login Count",
          "SSID Name", "Login 1", "Login 2", "Login 3"]
sheet = "Client"
row_index = 1
excelhelper.write_row(header, sheet, filename, row_index)

for client in client_db:
    row_index += 1
    new_row = [client]
    login_count = len(client_db[client])
    new_row.append(login_count)
    for date in client_db[client]:
        new_row.append(date)
    excelhelper.write_row(new_row, sheet, filename, row_index)
