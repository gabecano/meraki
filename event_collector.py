from tools import excelhelper
from tools import api_v1_common as av1c
import json

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
filename = "Workspace_Access_Counts"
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
        dev_des = DEV_DB[dev]
        user = find_dev_user(user_db, dev_des)
        # None(False) if no user associated with a device
        if user:
            try:
                net_id_url = url_filter.replace("NET_ID", NET_ID)
                dev_url_dict[dev_des] = net_id_url.replace(
                    "CLIENT_NAME", dev_des)
            except TypeError:
                continue
    return dev_url_dict


def gen_dev_access_db(DEV_EVENT_DB, NET_ID):
    """
    Takes event log and creates dict with access dates
    RETURNS: DEV_DB {'client_des': { 'network': 'net_name',
                                     'access_dates': [
                                        2023-10-01
                                        2023-11-09 ]
                    }
    """
    dev_access_db = {}
    for dev in DEV_EVENT_DB:
        data = DEV_EVENT_DB[dev]
        if dev not in dev_access_db.keys():
            # First time seeing device
            dev_access_db[dev] = {"network": NET_ID}
            dev_access_db[dev]["access_dates"] = []
        for entry in data:
            timestamp = entry["occurredAt"]
            # Timestamp format is YYYY-MM-DDTHH:MM:SS
            date = timestamp[:10]
            # No logic to catch users working overnight
            if date not in dev_access_db[dev]["access_dates"]:
                dev_access_db[dev]["access_dates"].append(date)
    return dev_access_db


def gen_dev_db(NET_ID):
    """
    Creates a dict of devices from event log
    Do better here :(
    RETURNS: DEV_DB {client_des: {'network':....} }
    """
    dev_db = {}
    # Pull all client devices for a network
    dev_url = (
        BASE_URL
        + "/networks/NET_ID/clients?"
        + "perPage=1000&"
        + "ip=10.&"
        + "timespan=2678400"
    )
    url = dev_url.replace("NET_ID", NET_ID)
    device_data = av1c.get_api(url)
    for dev in device_data:
        dev_des = dev["description"]
        dev_id = dev["id"]
        if dev_id not in dev_db.keys():
            dev_db[dev_id] = dev_des
    return dev_db


def gen_user_access_db(USER_DB, DEV_ACCESS_DB, NET_NAME):
    """
    Collects all device logins per user
    USER_EVENT_DB: { username : API_DATA_FROM_LOGS }
    DEV_DB { dev_name }
    RETURNS
    Nothing.  Writes to excel file
    """
    user_access_db = {}
    with open("access_log.txt", "w") as al:
        al.write(NET_NAME + " Device Count " + str(len(DEV_ACCESS_DB)) + "\n")
        for user in USER_DB:
            al.write("\tUser " + user + "\n")
            if user not in user_access_db.keys():
                # Create user with no access dates
                user_access_db[user] = []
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
                        if date not in user_access_db[user]:
                            user_access_db[user].append(date)
                except KeyError:
                    continue
                except TypeError:
                    print(user)
                    continue
    return user_access_db


def find_dev_user(USER_DB, DEV):
    """
    Find the matching user for a given device
    Returns: Key in User DB that matches or None
    """
    for key in USER_DB:
        if DEV in USER_DB[key]:
            return key
    # After checking all existing users
    return None


def map_dev_to_user(NET_ID):
    """
    Pull all devices with a user defined from a Meraki network
    RETURNS
    USER_DB = { 'username' : [device1, device2, ...] }
    """
    user_db = {}
    # Pull all client devices for a network
    dev_url = (
        BASE_URL
        + "/networks/NET_ID/clients?"
        + "perPage=1000&"
        + "ip=10.&"
        + "timespan=2678400"
    )
    url = dev_url.replace("NET_ID", NET_ID)
    device_data = av1c.get_api(url)
    for dev in device_data:
        user = dev["user"]
        # Use MAC here??
        dev_des = dev["description"]
        if user is None:
            continue
        elif user not in user_db.keys():
            # new user/device creation in hash table
            user_db[user] = [dev_des]
        else:
            # Additional device for existing user
            user_db[user].append(dev_des)
    return user_db


def process_dhcp_events(DEV_ACCESS_DB, USER_DB, NET_ID):
    """
    EVENT_DB: { USERNAME: API_DATA_FROM_LOGS }
    RETURNS
    Nothing.  Writes to excel file
    """
    net_name = net_dict[NET_ID]["name"]
    # This might not need to be done here...??
    for dev in DEV_ACCESS_DB:
        user_access_db = gen_user_access_db(USER_DB, DEV_ACCESS_DB, net_name)
        header = ["Client Name"]
        # Each month gets a column in header
        for mon in num_to_month:
            header.append(num_to_month[mon])
        sheet = net_name
        row_index = 1
        excelhelper.write_row(header, sheet, filename, row_index)
        for user in user_access_db:
            login_tally = []
            row_index += 1
            # Initialize row with client name
            new_row = [user]
            for mon in num_to_month:
                mnth_count = 0
                for entry in user_access_db[user]:
                    # access date format is YYYY-MM-DD
                    mnth = entry[5:7]
                    if mnth == mon:
                        mnth_count += 1
                login_tally.append(str(mnth_count))
            for entry in login_tally:
                new_row.append(entry)
            excelhelper.write_row(new_row, sheet, filename, row_index)


def query_url_dict(URL_DICT):
    """
    Take a dict and query API for each value
    URL_DICT: { KEY : URL_STRING }
    Returns
    EVENT_DB: { KEY: API_DATA_FROM_LOGS }
    """
    event_db = {}
    for key in URL_DICT:
        if len(key) < 4:
            continue
        print("Collecting logs for device:", key)
        url = URL_DICT[key]
        data = av1c.get_api(url)
        event_db[key] = data["events"]
    return event_db


# Collect network information from orgs
my_orgs = av1c.get_api(av1c.ORG_URL)
org_info = av1c.select_org(my_orgs)
net_info = av1c.process_org(org_info)
net_dict = av1c.build_net_dict(net_info)

# https://developer.cisco.com/meraki/api-v1/get-network-events/
dhcp_url_filter = (
    BASE_URL
    + "/networks/NET_ID/events?"
    + "productType=appliance&"  # needed for combined networks
    + "includedEventTypes[]=dhcp_lease&"
    + "perPage=1000"
)

for net_id in net_dict:
    net_name = net_dict[net_id]["name"]
    dev_db = gen_dev_db(net_id)
    print("Found", len(dev_db), "Devices in Network", net_name)
    user_db = map_dev_to_user(net_id)
    dev_url_dict = build_dev_urls(dev_db, user_db, net_id)
    print("Only", len(dev_url_dict), "devices have a user associated")
    dev_event_db = query_url_dict(dev_url_dict)
    print("Processing logs for all devices in:", net_name)
    dev_access_db = gen_dev_access_db(dev_event_db, net_id)
    print("Writing data to files for:", net_name)
    process_dhcp_events(dev_access_db, user_db, net_id)
