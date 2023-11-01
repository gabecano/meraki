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
url_filter = (
    BASE_URL
    + "/networks/NET_ID/events?"
    + "productType=appliance&"  # needed for combined networks
    + "includedEventTypes[]=dhcp_lease&"
    + "perPage=50"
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


def combined_network(NET_ID, NET_DICT):
    """
    Accept a network ID
    Check NET_DICT to see if it has multiple network types.
    Relies on NET_DICT
    """
    print(NET_DICT[NET_ID]["type"])


def process_dhcp_events(EVENT_DB):
    """
    EVENT_DB: { NET_ID: API_DATA_FROM_LOGS }
    RETURNS
    Nothing.  Writes to excel file
    """
    # Process clients by networks
    for net_id in EVENT_DB:
        net_name = net_dict[net_id]["name"]
        print("Processing Network", net_name)
        dev_db = extract_dev_names(EVENT_DB[net_id], net_name)

        # Need a new functino here to map devices to users
        user_db = map_dev_to_user(dev_db, net_id)
        print(user_db)
        header = ["Client Name", "Days Used"]
        sheet = net_name
        row_index = 1
        excelhelper.write_row(header, sheet, filename, row_index)
        for client in dev_db:
            row_index += 1
            # Initialize list with client name
            new_row = [client]
            login_count = len(dev_db[client]["access_dates"])
            new_row.append(login_count)
            excelhelper.write_row(new_row, sheet, filename, row_index)


def extract_dev_names(DATA, NET_NAME):
    """
    Take event data and output it to excel
    RETURNS: CLIENT_DB {client_des: {'network':....} }
    """
    # Data processing
    # Reset client db for a new network
    dev_db = {}
    for entry in DATA:
        client_des = entry["clientDescription"]
        if client_des not in dev_db.keys():
            # First time seeing user
            dev_db[client_des] = {"network": NET_NAME}
            dev_db[client_des]["access_dates"] = []
        timestamp = entry["occurredAt"]
        # Process timestamp YYYY-MM-DD
        date = timestamp[:10]
        # No logic to catch users working overnight
        if date not in dev_db[client_des]["access_dates"]:
            dev_db[client_des]["access_dates"].append(date)

    return dev_db


def map_dev_to_user(DEV_DB, NET_ID):
    """
    Accept a device db dictionary
    Pull username out of Meraki
    """
    # This is is very slow to pull one client at a time.
    # Pull all of them and create the mapping locally
    user_db = {}
    for dev in DEV_DB:
        # Some clients have no description
        if dev == None:
            continue
        # print("Mapping dev", dev, "in network", NET_ID)
        url_filter = BASE_URL + "/networks/NET_ID/clients?" + "description=" + dev
        url = url_filter.replace("NET_ID", NET_ID)
        client_data = query_single_url(url, NET_ID)
        if len(client_data) > 0:
            user = client_data[0]["user"]
            if user not in user_db.keys():
                user_db[user] = []
                user_db[user].append(dev)
    return user_db


def query_single_url(URL, NET_ID):
    """
    Take a single URL and hit the API for data
    URL: string
    Returns
    DATA: json data
    """
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": OS_API_KEY,
    }
    response = requests.request("GET", URL, headers=headers, data=None)
    data = response.json()
    return data


def query_urls(URL_DICT):
    """
    Take a list of URLS and hit the API for data
    URL_DICT: { NET_ID: URL_STRING }
    Returns
    EVENT_DB: { NET_ID: API_DATA_FROM_LOGS }
    """
    event_db = {}
    for net_id in URL_DICT:
        net_name = net_dict[net_id]["name"]
        print("Collecting logs from network", net_name)
        url = URL_DICT[net_id]
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Cisco-Meraki-API-Key": OS_API_KEY,
        }
        response = requests.request("GET", url, headers=headers, data=None)
        data = response.json()
        event_db[net_id] = data["events"]
    return event_db


# Check if networks in the org are combined
print("Creating URL endpoints...")
url_dict = build_net_urls(net_dict, url_filter)

print("Gathering data from API...")
event_db = query_urls(url_dict)

print("Starting client processing...")
process_dhcp_events(event_db)
