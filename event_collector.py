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
    + "perPage=1000"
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
    for net_id in EVENT_DB:
        dev_db = {}  # Maps client device description to access date
        user_db = {}  # Maps usernames to client devices
        net_name = net_dict[net_id]["name"]
        dev_db = extract_dev_names(EVENT_DB[net_id], net_name)
        print("Processing", len(dev_db), "Devices in Network", net_name)
        user_db = map_dev_to_user(net_id)
        access_db = create_access_db(user_db, dev_db, net_name)
        # Create excel headers
        header = ["Client Name", "Days Used"]
        sheet = net_name
        row_index = 1
        excelhelper.write_row(header, sheet, filename, row_index)
        for user in access_db:
            row_index += 1
            # Initialize list with client name
            new_row = [user]
            login_count = len(access_db[user])
            new_row.append(login_count)
            excelhelper.write_row(new_row, sheet, filename, row_index)


def create_access_db(USER_DB, DEV_DB, NET_NAME):
    """
    USER_DB: { NET_ID: API_DATA_FROM_LOGS }
    DEV_DB
    RETURNS
    Nothing.  Writes to excel file
    """
    access_db = {}
    with open("access_log.txt", "w+") as al:
        al.write(NET_NAME + " Device Count " + str(len(DEV_DB)) + "\n")
        for user in USER_DB:
            al.write("User " + user + "\n")
            if user not in access_db.keys():
                # Create user with no access dates
                access_db[user] = []
            # Most users have multiple devices
            dev_list = USER_DB[user]
            for dev in dev_list:
                al.write("\tDevice Description " + str(dev) + "\n")
                al.write("\t\tAccess Dates\n")
                try:
                    dates = DEV_DB[dev]["access_dates"]
                    if len(dates) == 0:
                        al.write("\t\tNONE\n")
                        continue
                    for date in dates:
                        al.write("\t\t" + date + "\n")
                        if date not in access_db[user]:
                            access_db[user].append(date)
                except KeyError:
                    continue
    return access_db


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

    # Will need to query event logs per device here...

    return dev_db


def find_dev_user(USER_DB, DEV):
    for key in USER_DB:
        if DEV in USER_DB[key]:
            return key
    # After checking all existing users
    return None


def map_dev_to_user(NET_ID):
    """
    Accept a device db dictionary
    Pull username out of Meraki
    """
    # This is is very slow to pull one client at a time.
    # user_deb = { 'username' : [device1, device2, ...] }
    user_db = {}

    # Pull all clients for a network
    dev_url = BASE_URL + "/networks/NET_ID/clients?perPage=500"
    url = dev_url.replace("NET_ID", NET_ID)
    client_data = query_single_url(url, NET_ID)
    # Create hash table to use locally
    for dev in client_data:
        # Lost of device have no associated user
        if dev["user"] is None:
            continue
        user = dev["user"]
        dev_des = dev["description"]
        if user not in user_db.keys():
            # new user creation in hash table
            user_db[user] = [dev_des]
        else:
            # Additional device for existing user
            user_db[user].append(dev_des)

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


def query_net_urls(URL_DICT):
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

# Create a dict of URLs per client
print("Gathering data from API...")
event_db = query_net_urls(url_dict)

print("Starting client processing...")
process_dhcp_events(event_db)
