# new meraki backup script that leverages version 1 of the API
import api_v1_common as av1c
import meraki
import json
import os
import time

OS_API_KEY = av1c.OS_API_KEY
OS_CWD = os.getcwd()
BASE_URL = av1c.BASE_URL


def build_urls(TABLE):
    """
    Receive a list of lists then construct all the URLs that will be accessed.
    Will need to be updated as the API evolves.
    Opportunity for async, multithreading here
    """
    url_list = []
    for urn_parts in TABLE:
        url_candidate = BASE_URL
        # urn parts lists are variable length
        for urn_str in urn_parts:
            url_candidate += "/" + urn_str

        url = url_candidate.rstrip()
        url_list.append(url)

    return url_list


def build_net_dict(NET_LIST):
    """
    Flatten the list of net dictionaries into a single dictionary
    The net_id is the new key, value is more dictionaries
    { EX_NET_ID :
        {'name': 'EXMAPLE_NETWORK', 'type': [appliance, switch]},
        ....
    }
    """
    net_dict = {}

    for net in NET_LIST:
        net_id = net["id"]
        net_type = []
        # Only SPColo MDC - VPN has multiple types.
        for i in range(len(net["productTypes"])):
            net_type.append(net["productTypes"][i])
        net_dict[net_id] = {"name": net["name"]}
        net_dict[net_id]["type"] = net_type
    return net_dict


def get_filepath(FOLDER, NET_NAME):
    """
    Generates file and directory structure
    Parameters:
        FOLDER: string of network type(appliance, switch, etc)
        NET_NAME: string of name, may include spaces etc

    Returns:
        file_path: OS specific full file path with extension
    """
    folder_path = os.path.join(OS_CWD, FOLDER, NET_NAME)

    # Create the folder structure if needed
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    # Construct the specific filename, suffix and location
    filename = time.strftime("%Y%m%d_%H%M%S") + ".json"
    file_path = os.path.join(folder_path, filename)
    return file_path


def process_appliance(NET_ID, NET_NAME):
    """
    Gather configuration on appliances in a network
    """
    file_path = get_filepath("appliances", NET_NAME)
    parse_net_urls(appliance_urls, NET_ID)
    with open(file_path, "w", encoding="utf-8") as jf:
        json.dump(net_dict[NET_ID], jf, ensure_ascii=False, indent=4)
    # Document new config file in inventory
    file_list.append(file_path)


def process_switch(NET_ID, NET_NAME):
    """
    Gather configuration on switches in a network
    """
    file_path = get_filepath("switches", NET_NAME)
    parse_net_urls(switch_urls, NET_ID)
    with open(file_path, "w", encoding="utf-8") as jf:
        json.dump(net_dict[NET_ID], jf, ensure_ascii=False, indent=4)
    # Document new config file in inventory
    file_list.append(file_path)


def process_ssids(NET_ID):
    """
    Accepts a string NET_ID assumed to have SSIDs
    Creates URLs specific to SSIDs
    Calls parsing logic for new URL list on a network
    Returns nothing
    """
    net_url = "/networks/" + NET_ID + "/wireless/ssids"
    ssid_list = net_dict[NET_ID][net_url]
    for ele in ssid_list:
        ssid_num_url = []
        num = str(ele["number"])
        # Assume disabled SSIDs have default config, could be false
        if ele["enabled"]:
            print("\t", ele["name"], "SSID #", num)
            for url in ssid_urls:
                # Create SSID number specific URLs
                ssid_num_url.append(url.replace("number", num))
            parse_net_urls(ssid_num_url, NET_ID)


def process_wireless(NET_ID, NET_NAME):
    """
    Gather configuration on wireless APs in a network
    """
    file_path = get_filepath("wireless", NET_NAME)
    # Only non-SSID specific settings in call below
    parse_net_urls(wireless_urls, NET_ID)
    # We should know which SSIDs are active now
    process_ssids(NET_ID)
    with open(file_path, "w", encoding="utf-8") as jf:
        json.dump(net_dict[NET_ID], jf, ensure_ascii=False, indent=4)
    # Document new config file in inventory
    file_list.append(file_path)


def select_org_nets(ORG_DATA):
    """
    ORG_LIST: List of dictionaries
    net_list: List of dictionaries
    """
    org_id = None
    selected_org = None
    org_list = []
    # Limited to orgs associated with API key
    for org in ORG_DATA:
        print(org["name"])
        org_list.append(org["name"])

    while selected_org not in org_list:
        selected_org = input("Type name of organization to backup:")

    for org in ORG_DATA:
        if org["name"] == selected_org:
            org_id = org["id"]

    print("Selected organization", selected_org)
    print("Org ID is", org_id)
    url = f"https://api.meraki.com/api/v1/organizations/{org_id}/networks"
    net_list = av1c.get_api(url)

    return net_list


def parse_net_urls(URL_LIST, NET_ID):
    """
    Accepts a URL list and populates in Meraki network ID
    Calls API against that network ID for all URLs
    Update data net_dict data structure
    """
    # This function is highly utilized and should be optimized
    for url in URL_LIST:
        # Replace generic URL with actual endpoint URL
        new_url = url.replace("networkId", NET_ID)
        json_data = av1c.get_api(new_url)
        # Human friendly URL that specifies config section
        url_suffix = new_url.removeprefix(BASE_URL)
        # Key is the URL endpoint, value is the data
        net_dict[NET_ID][url_suffix] = json_data


# Start main
start_time = time.time()

# Create checkpoint list of config files
file_list = []
checkpoint = time.strftime("%Y%m%d_%H%M%S") + ".txt"

dashboard = meraki.DashboardAPI(OS_API_KEY)

# Returns JSON payload and outputs some HTTPS status codes
my_orgs = dashboard.organizations.getOrganizations()

net_list = select_org_nets(my_orgs)
net_dict = build_net_dict(net_list)

# Load user selected configuration sections and convert to API URL
table = av1c.read_mappings()
url_list = build_urls(table)

# Sort URL based on device type
appliance_urls = []
switch_urls = []
wireless_urls = []
# Subset of wireless
ssid_urls = []

for url in url_list:
    if "devices" in url:
        # Come back and fix this later
        continue
    if "appliance" in url:
        appliance_urls.append(url)
    if "switch" in url:
        switch_urls.append(url)
    if "wireless" in url:
        if "number" in url:
            ssid_urls.append(url)
        else:
            # Generic MR query
            wireless_urls.append(url)

# Run API calls type for network type
for net in net_dict:
    # Breaks if network has more than one type
    net_name = net_dict[net]["name"]
    net_type = net_dict[net]["type"][0]

    if net_type == "appliance":
        print("Processing appliances in", net_name)
        process_appliance(net, net_name)
    if net_type == "switch":
        print("Processing switches in", net_name)
        process_switch(net, net_name)
    if net_type == "wireless":
        print("Processing access points in", net_name)
        process_wireless(net, net_name)

# Update checkpoint inventory file with all created configs
folder_path = os.path.join(OS_CWD, "checkpoint")

if not os.path.exists(folder_path):
    os.makedirs(folder_path)

chkpnt_path = os.path.join(folder_path, checkpoint)

with open(chkpnt_path, "w") as ifp:
    for cfg_file in file_list:
        ifp.write(cfg_file + "\n")

elapsed_time = time.time() - start_time
print("Script executed in", "{:.2f}".format(elapsed_time), "seconds")
print("List of config files located at\n", chkpnt_path)
# Script execution takes around 120 seconds
