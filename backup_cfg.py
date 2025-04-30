# new meraki backup script that leverages version 1 of the API
from tools import api_v2_common as ac
import json
import os
import time

VERSION = "4.0"
OS_API_KEY = ac.OS_API_KEY
OS_CWD = os.getcwd()
BASE_URL = ac.BASE_URL
cfg_list = []
org_urls = []
org_dict = {}
appliance_urls = []
switch_urls = []
wireless_urls = []
app_serial_url = []
sw_serial_url = []
ap_serial_url = []
ssid_urls = []


def build_urls(TABLE):
    """Receive a list of lists then construct URLs that will be accessed.
    Will need to be updated as the API evolves.
    Opportunity for async, multithreading here"""
    # TODO: Implement async or multithreading to optimize URL construction
    url_list = []
    for urn_parts in TABLE:
        url_candidate = BASE_URL
        # urn parts lists are variable length
        for urn_str in urn_parts:
            url_candidate += "/" + urn_str

        url = url_candidate.rstrip()
        url_list.append(url)

    return url_list


def check_switch_stacks(NET_ID):
    """Grab information on switch stacks
    Gather info on any Layer 3 interfaces"""
    net_url = "/networks/" + NET_ID + "/switch/stacks"
    stack_list = net_dict[NET_ID][net_url]
    for ele in stack_list:
        stack_id = ele["id"]
        new_url = BASE_URL + net_url + "/" + stack_id + "/routing/interfaces"
        process_net_url(NET_ID, new_url)
        json_data = ac.get_api(new_url)
        for entry in json_data:
            int_id = entry["interfaceId"]
            name = entry["name"]
            vlanid = entry["vlanId"]
            print("\t VLAN", vlanid, "-", name)
            int_url = new_url + "/" + int_id + "/dhcp"
            process_net_url(NET_ID, int_url)


def process_appliance(NET_ID, NET_NAME):
    """
    Gather configuration on appliances in a network
    """
    parse_net_urls(appliance_urls, NET_ID)
    parse_serial_urls(app_serial_url, NET_ID)
    vc_url = BASE_URL + "/networks/" + NET_ID + "/appliance/vlans/settings"
    vlan_status = ac.get_api(vc_url)
    if vlan_status["vlansEnabled"]:
        process_vlans(NET_ID)
    file_path = ac.get_filepath(NET_NAME, "appliances", ".json")
    write_reset_dict(NET_ID, NET_NAME, file_path)


def write_reset_dict(NET_ID, NET_NAME, file_path):
    """Save configuration data to a file for network
    Combined networks need to save the config separately"""
    with open(file_path, "w", encoding="utf-8") as jf:
        json.dump(net_dict[NET_ID], jf, ensure_ascii=False, indent=4)
    # Document new config file in inventory
    cfg_list.append(file_path)
    net_type_list = net_dict[NET_ID]["type"]
    net_dict[NET_ID] = {}
    net_dict[NET_ID]["name"] = NET_NAME
    net_dict[NET_ID]["type"] = net_type_list


def process_switch(NET_ID, NET_NAME):
    """
    Gather configuration on switches in a network
    """
    parse_net_urls(switch_urls, NET_ID)
    parse_serial_urls(sw_serial_url, NET_ID)
    file_path = ac.get_filepath(NET_NAME, "switches", ".json")
    write_reset_dict(NET_ID, NET_NAME, file_path)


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


def process_vlans(NET_ID):
    """
    Accepts a string NET_ID
    Creates URL entry for each VLAN in a network
    Returns nothing
    """
    net_url = BASE_URL + "/networks/" + NET_ID + "/appliance/vlans"
    vlan_list = ac.get_api(net_url)
    for ele in vlan_list:
        num = str(ele["id"])
        print("\t", ele["name"], "- VLAN", num)
        vlan_url = net_url + "/" + num
        # Key is the URL endpoint, value is the data
        net_dict[NET_ID][vlan_url] = ele


def process_wireless(NET_ID, NET_NAME):
    """
    Gather configuration on wireless APs in a network
    """
    # Only non-SSID specific settings in call below
    parse_net_urls(wireless_urls, NET_ID)
    parse_serial_urls(ap_serial_url, NET_ID)
    # We should know which SSIDs are active now
    process_ssids(NET_ID)
    file_path = ac.get_filepath(NET_NAME, "wireless", ".json")
    write_reset_dict(NET_ID, NET_NAME, file_path)


def parse_net_urls(URL_LIST, NET_ID):
    """Accepts a URL list and populates in Meraki network ID
    Calls API against that network ID for all URLs
    Update data net_dict data structure"""
    # This function is highly utilized and should be optimized
    for url in URL_LIST:
        # Replace generic URL with actual endpoint URL
        new_url = url.replace("networkId", NET_ID)
        process_net_url(NET_ID, new_url)


def parse_org_urls(URL_LIST, ORG_ID):
    """Accepts a URL list and populates in Meraki org ID"""
    for url in URL_LIST:
        # Replace generic RUL with actual enpoint URL
        new_url = url.replace("orgId", ORG_ID)
        process_org_url(ORG_ID, new_url)


def parse_serial_urls(URL_LIST, NET_ID):
    """
    Accepts a URL list and serial number list
    Calls API against list of serial numbers for all URLs
    Update data net_dict data structure
    """
    serial_nums = []
    serial_data = ac.get_api(dev_url)
    url_suffix = dev_url.removeprefix(BASE_URL)
    net_dict[NET_ID][url_suffix] = serial_data
    for ele in serial_data:
        serial_nums.append(ele["serial"])
        print("\t", ele["name"])
    # This function is highly utilized and should be optimized
    for url in URL_LIST:
        for ser in serial_nums:
            # Replace generic URL with actual endpoint URL
            new_url = url.replace("serial", ser)
            json_data = ac.get_api(new_url)
            # Human friendly URL that specifies config section
            url_suffix = new_url.removeprefix(BASE_URL)
            # Key is the URL endpoint, value is the data
            net_dict[NET_ID][url_suffix] = json_data


def process_net_url(NET_ID, URL):
    """Accepts a single NET_ID and URL
    Calls API endpoing for that URL
    Update data net_dict data structure"""
    json_data = ac.get_api(URL)
    url_suffix = URL.removeprefix(BASE_URL)
    net_dict[NET_ID][url_suffix] = json_data


def process_org_url(ORG_ID, URL):
    """Accepts a single org ID and URL
    Calls API endpoing for that URL
    Update data net_dict data structure"""
    json_data = ac.get_api(URL)
    url_suffix = URL.removeprefix(BASE_URL)
    org_dict[url_suffix] = json_data


# Start main
start_time = time.time()
print("Script Version", VERSION)

# Collect network information from orgs
my_orgs = ac.get_api(ac.ORG_URL)
org_info = ac.select_org(my_orgs)

# Load user selected configuration sections and convert to API URL
table = ac.read_mappings()
url_list = build_urls(table)

for url in url_list:
    if "organizations" in url:
        org_urls.append(url)
        continue
    if "appliance" in url:
        if "devices" in url:
            app_serial_url.append(url)
        elif "vlan" not in url:
            appliance_urls.append(url)
    if "switch" in url:
        if "devices" in url:
            sw_serial_url.append(url)
        else:
            switch_urls.append(url)
    if "wireless" in url:
        if "number" in url:
            ssid_urls.append(url)
        elif "devices" in url:
            ap_serial_url.append(url)
        else:  # Generic MR query
            wireless_urls.append(url)

# Collect network information from prod org
net_info = ac.get_org_nets(org_info)
parse_org_urls(org_urls, org_info[1])

# Print Org level infor into networks file/folder
file_path = ac.get_filepath(org_info[0], "networks", ".json")
with open(file_path, "w", encoding="utf-8") as jf:
    merged_data = {"net_info": net_info, "org_dict": org_dict}
    json.dump(merged_data, jf, ensure_ascii=False, indent=4)
cfg_list.append(file_path)

net_dict = ac.build_net_dict(net_info)
print("Networks to process:", len(net_dict))


# Run API calls type for network type
for net in net_dict:
    # Breaks if network has more than one type
    net_name = net_dict[net]["name"]
    if len(net_dict[net]["type"]) > 1:
        net_type = "combined"
    else:
        net_type = net_dict[net]["type"][0]
    dev_url = BASE_URL + "/networks/" + net + "/devices"

    if net_type == "appliance":
        print("Processing appliances in", net_name)
        process_appliance(net, net_name)
    if net_type == "switch":
        print("Processing switches in", net_name)
        process_switch(net, net_name)
    if net_type == "wireless":
        print("Processing access points in", net_name)
        process_wireless(net, net_name)
    if net_type == "combined":
        if "appliance" in net_dict[net]["type"]:
            print("Processing appliances in", net_name)
            process_appliance(net, net_name)
        if "switch" in net_dict[net]["type"]:
            print("Processing switches in", net_name)
            process_switch(net, net_name)
        if "wireless" in net_dict[net]["type"]:
            print("Processing access points in", net_name)
            process_wireless(net, net_name)

# Update checkpoint inventory file with all created configs
file_path = ac.get_filepath(org_info[0], "checkpoint", ".txt")

with open(file_path, "w") as ifp:
    for cfg_file in cfg_list:
        cfg_size = os.path.getsize(cfg_file)
        # Validate configuration file size against configurable thresholds
        MIN_CFG_SIZE = 1000  # Minimum size in bytes
        MAX_CFG_SIZE = 100000  # Maximum size in bytes
        if not (MIN_CFG_SIZE <= cfg_size <= MAX_CFG_SIZE):
            print(f"Warning: {cfg_file} size is unexpected: {cfg_size} bytes")
        hr_cfg_size = "{:.1f}".format(cfg_size / 1000)
        out_line = cfg_file + ", " + str(hr_cfg_size) + " kB\n"
        ifp.write(out_line)

elapsed_time = time.time() - start_time
print("Script executed in", "{:.1f}".format(elapsed_time), "seconds")
print("List of config files located at\n", file_path)
print("Script complete")
