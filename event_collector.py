from tools import excelhelper
from tools import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
filename = "SAMPLE_EVENTS"
client_db = {}

# Collect network information from orgs
my_orgs = av1c.get_api(av1c.ORG_URL)
org_info = av1c.select_org(my_orgs)
net_info = av1c.process_org(org_info)
net_dict = av1c.build_net_dict(net_info)


# Will need to cross reference this with username from Network Wide info
def combined_network(NET_ID, NET_DICT):
    """
    Accept a network ID
    Check NET_DICT to see if it has multiple network types.
    Relies on NET_DICT
    """
    print(NET_DICT[NET_ID]["type"])


def create_excel(DATA):
    """
    Take event data and output it to excel
    RETURNS: CLIENT_DB {client_des: []}
    """
    table = []
    sheet = "Default"
    row_index = 1
    header = ["Timestamp", "Client", "Event", "Device Name"]
    excelhelper.write_row(header, sheet, filename, row_index)

    # Data processing
    for entry in DATA["events"]:
        client_des = entry["clientDescription"]
        if client_des not in client_db.keys():
            client_db[client_des] = []
        dev_name = entry["deviceName"]
        event = entry["description"]
        timestamp = entry["occurredAt"]
        new_row = [timestamp, client_des, event, dev_name]
        table.append(new_row)
        # For debugging
        if row_index == 1:
            print(json.dumps(entry, indent=4))
        row_index += 1
        excelhelper.write_row(new_row, sheet, filename, row_index)

    # Created from Event Log.
    # Search for rogue users?
    write_mappings(table, "local_ver.csv")
    return client_db


# {client_des: ["Network", "Username"]}
def build_user_db(CLIENT_DB):
    """
    CLIENT_BD: dictionary of client from APs
    """


def write_mappings(table, filename):
    """
    Parameters
    ----------
    table : list of lists
        2 dimensional array where table[row][column] = value
    filename : string
        name of the csv file with assignments

    Returns
    -------
        nothing
    """
    outfile = open(filename, "w")
    rows = ""
    for row in table:
        for cell in row:
            if "\n" in cell:
                rows += cell
            else:
                rows += cell + ","
        rows += "\n"
    outfile.write(rows)
    outfile.close()


# Debug network info collection
# Check if networks in the org are combined

# (Dis)Association is noise
# WPA Authentication seems relevant
# https://developer.cisco.com/meraki/api-v1/get-network-events/
url = (
    BASE_URL
    + "/networks/L_600104650347148288/events?"
    + "productType=wireless&"  # needed for combined networks
    + "excludedEventTypes[]=association&"
    + "excludedEventTypes[]=disassociation&"
    + "excludedEventTypes[]=auto_tx_power_change&"
    + "clientName=Scotts-iPhone&"
    + "perPage=500"
)

headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Cisco-Meraki-API-Key": OS_API_KEY,
}

response = requests.request("GET", url, headers=headers, data=None)
json_resp = json.dumps(response.json(), indent=4)
data = response.json()


client_db = create_excel(data)
