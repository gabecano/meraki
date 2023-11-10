from tools import excelhelper
from tools import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
filename = "SAMPLE_EVENTS"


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


# Will need to cross reference this with username from Network Wide info
def build_dev_urls(DEV_DB, USER_DB, NET_ID):
    """
    USER_DB: {'username': ...}
    Returns
        { username : user_url }
    """
    dev_url_dict = {}

    url_filter = (
        BASE_URL
        + "/networks/NET_ID/events?"
        + "productType=appliance&"  # needed for combined networks
        + "includedEventTypes[]=dhcp_lease&"
        + "clientName=CLIENT_NAME&"  # Do this by mac instead?
        + "perPage=900"
    )
    for dev in DEV_DB:
        # Returns None if no user associated with that device
        user = find_dev_user(user_db, dev)
        if user:
            try:
                # print("Creating URLs for", net_dict[net_id]["name"])
                net_id_url = url_filter.replace("NET_ID", NET_ID)
                dev_url_dict[dev] = net_id_url.replace("CLIENT_NAME", dev)
            except TypeError:
                continue
    return dev_url_dict


def combined_network(NET_ID, NET_DICT):
    """
    Accept a network ID
    Check NET_DICT to see if it has multiple network types.
    Relies on NET_DICT
    """
    print(NET_DICT[NET_ID]["type"])


def process_dhcp_events(EVENT_DB, DEV_EVENT_DB, USER_DB, NET_ID):
    """
    EVENT_DB: { USERNAME: API_DATA_FROM_LOGS }
    RETURNS
    Nothing.  Writes to excel file
    """
    num_to_month = {
        "01": "Jan",
        "02": "Feb",
        "03": "Mar",
        "04": "Apr",
        "05": "May",
        "06": "Jun",
        "07": "Jul",
        "08": "Aug",
        "09": "Sep",
        "10": "Oct",
        "11": "Nov",
        "12": "Dec",
    }
    net_name = net_dict[NET_ID]["name"]
    # We now have more data
    dev_access_db = gen_dev_access_db(DEV_EVENT_DB, NET_ID)
    for dev in DEV_EVENT_DB:
        access_db = create_access_db(USER_DB, DEV_EVENT_DB, dev_access_db, net_name)
        # Create excel headers
        header = ["Client Name"]
        for mon in num_to_month:
            header.append(num_to_month[mon])
        sheet = net_name
        row_index = 1
        excelhelper.write_row(header, sheet, filename, row_index)
        for user in access_db:
            login_tally = []
            row_index += 1
            # Initialize list with client name
            new_row = [user]
            for mon in num_to_month:
                mnth_count = 0
                for entry in access_db[user]:
                    mnth = entry[5:7]
                    if mnth == mon:
                        mnth_count += 1
                login_tally.append(str(mnth_count))
            for entry in login_tally:
                new_row.append(entry)
            excelhelper.write_row(new_row, sheet, filename, row_index)


def create_access_db(USER_DB, DEV_EVENT_DB, DEV_ACCESS_DB, NET_NAME):
    """
    Collects all device logins per user
    USER_EVENT_DB: { username : API_DATA_FROM_LOGS }
    DEV_DB { dev_name }
    RETURNS
    Nothing.  Writes to excel file
    """
    access_db = {}
    with open("access_log.txt", "w+") as al:
        al.write(NET_NAME + " Device Count " + str(len(DEV_ACCESS_DB)) + "\n")
        for user in USER_DB:
            al.write("\tUser " + user + "\n")
            if user not in access_db.keys():
                # Create user with no access dates
                access_db[user] = []
            # Most users have multiple devices
            for dev in USER_DB[user]:
                al.write("\t\tDevice Description " + str(dev) + "\n")
                al.write("\t\t\tAccess Dates\n")
                try:
                    dates = DEV_ACCESS_DB[dev]["access_dates"]
                    if len(dates) == 0:
                        al.write("\t\t\tNONE\n")
                        continue
                    for date in dates:
                        al.write("\t\t\t" + date + "\n")
                        if date not in access_db[user]:
                            access_db[user].append(date)
                except KeyError:
                    continue
                except TypeError:
                    print(user)
                    continue
    return access_db


def gen_dev_db(EVENT_DB, NET_ID):
    """
    RETURNS: DEV_DB {client_des: {'network':....} }
    """
    # Data processing
    # Reset client db for a new network
    dev_db = {}
    for entry in EVENT_DB:
        # Bad key, use MAC-Address instead
        client_des = entry["clientDescription"]
        if client_des not in dev_db.keys():
            # First time seeing user
            dev_db[client_des] = {"network": NET_ID}
            dev_db[client_des]["access_dates"] = []
        timestamp = entry["occurredAt"]
        # Process timestamp YYYY-MM-DD
        date = timestamp[:10]
        # No logic to catch users working overnight
        if date not in dev_db[client_des]["access_dates"]:
            dev_db[client_des]["access_dates"].append(date)
    return dev_db


def gen_dev_access_db(DEV_EVENT_DB, NET_ID):
    """
    RETURNS: DEV_DB {client_des: {'network':....} }
    """
    # Data processing
    # Reset client db for a new network
    dev_access_db = {}
    for dev in DEV_EVENT_DB:
        data = DEV_EVENT_DB[dev]
        if dev not in dev_access_db.keys():
            # First time seeing user
            dev_access_db[dev] = {"network": NET_ID}
            dev_access_db[dev]["access_dates"] = []
        for entry in data:
            # Bad key, use MAC-Address instead
            timestamp = entry["occurredAt"]
            # Process timestamp YYYY-MM-DD
            date = timestamp[:10]
            # No logic to catch users working overnight
            if date not in dev_access_db[dev]["access_dates"]:
                dev_access_db[dev]["access_dates"].append(date)
    return dev_access_db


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
    dev_url = BASE_URL + "/networks/NET_ID/clients?perPage=1000"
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


def query_dev_urls(DEV_URL_DICT):
    """
    Take a list of URLS and hit the API for data
    URL_DICT: { NET_ID: URL_STRING }
    Returns
    EVENT_DB: { NET_ID: API_DATA_FROM_LOGS }
    """
    dev_event_db = {}
    for dev in DEV_URL_DICT:
        print("Processing Device:", dev)
        if len(dev) < 4:
            continue
        url = DEV_URL_DICT[dev]
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "X-Cisco-Meraki-API-Key": OS_API_KEY,
        }
        response = requests.request("GET", url, headers=headers, data=None)
        data = response.json()
        dev_event_db[dev] = data["events"]
    return dev_event_db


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


# Check if networks in the org are combined
print("Creating URL endpoints...")
url_dict = build_net_urls(net_dict, url_filter)
event_db = query_net_urls(url_dict)

for net_id in net_dict:
    net_name = net_dict[net_id]["name"]
    dev_db = gen_dev_db(event_db[net_id], net_id)
    print("Found", len(dev_db), "Devices in Network", net_name)
    user_db = map_dev_to_user(net_id)
    dev_url_dict = build_dev_urls(dev_db, user_db, net_id)
    print("Only", len(dev_url_dict), "devices have a user associated")
    dev_event_db = query_dev_urls(dev_url_dict)
    with open("dev_event_db.txt", "w+") as dedb:
        json_out = json.dumps(dev_event_db, indent=4)
        dedb.write(json_out)
    process_dhcp_events(event_db, dev_event_db, user_db, net_id)
