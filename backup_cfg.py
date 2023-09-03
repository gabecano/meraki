# new meraki backup script that leverages version 1 of the API
import api_v1_common as av1c
import json
import os
import time

OS_API_KEY = av1c.OS_API_KEY
OS_CWD = os.getcwd()
BASE_URL = av1c.BASE_URL
cfg_list = []
appliance_urls = []
switch_urls = []
wireless_urls = []
app_serial_url = []
sw_serial_url = []
ap_serial_url = []
ssid_urls = []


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


def process_appliance(NET_ID, NET_NAME):
    """
    Gather configuration on appliances in a network
    """
    parse_net_urls(appliance_urls, NET_ID)
    parse_serial_urls(app_serial_url, NET_ID)
    vc_url = BASE_URL + "/networks/" + NET_ID + "/appliance/vlans/settings"
    vlan_status = av1c.get_api(vc_url)
    if vlan_status["vlansEnabled"]:
        process_vlans(NET_ID)
    file_path = av1c.get_filepath("appliances", NET_NAME)
    with open(file_path, "w", encoding="utf-8") as jf:
        json.dump(net_dict[NET_ID], jf, ensure_ascii=False, indent=4)
    # Document new config file in inventory
    cfg_list.append(file_path)


def process_switch(NET_ID, NET_NAME):
    """
    Gather configuration on switches in a network
    """
    parse_net_urls(switch_urls, NET_ID)
    parse_serial_urls(sw_serial_url, NET_ID)
    file_path = av1c.get_filepath("switches", NET_NAME)
    with open(file_path, "w", encoding="utf-8") as jf:
        json.dump(net_dict[NET_ID], jf, ensure_ascii=False, indent=4)
    # Document new config file in inventory
    cfg_list.append(file_path)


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
    vlan_list = av1c.get_api(net_url)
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
    file_path = av1c.get_filepath("wireless", NET_NAME)
    with open(file_path, "w", encoding="utf-8") as jf:
        json.dump(net_dict[NET_ID], jf, ensure_ascii=False, indent=4)
    # Document new config file in inventory
    cfg_list.append(file_path)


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


def parse_serial_urls(URL_LIST, NET_ID):
    """
    Accepts a URL list and serial number list
    Calls API against list of serial numbers for all URLs
    Update data net_dict data structure
    """
    serial_nums = []
    serial_data = av1c.get_api(dev_url)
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
            json_data = av1c.get_api(new_url)
            # Human friendly URL that specifies config section
            url_suffix = new_url.removeprefix(BASE_URL)
            # Key is the URL endpoint, value is the data
            net_dict[NET_ID][url_suffix] = json_data


# Start main
start_time = time.time()

# Collect network information from orgs
my_orgs = av1c.get_api(av1c.ORG_URL)
org_info = av1c.select_org(my_orgs)
net_info = av1c.process_org(org_info)

# Collect SD-WAN firewall rules
sdwan_url = BASE_URL + "/organizations/" + \
    org_info[1] + "/appliance/vpn/vpnFirewallRules"
sdwan_fw = av1c.get_api(sdwan_url)

vpn_url = BASE_URL + "/organizations/" + \
    org_info[1] + "/appliance/vpn/thirdPartyVPNPeers"
vpn = av1c.get_api(vpn_url)

file_path = av1c.get_filepath("networks", org_info[0])
with open(file_path, "w", encoding="utf-8") as jf:
    json.dump(net_info, jf, ensure_ascii=False, indent=4)
    json.dump(sdwan_fw["rules"], jf, ensure_ascii=False, indent=4)
    json.dump(vpn["peers"], jf, ensure_ascii=False, indent=4)
cfg_list.append(file_path)

net_dict = av1c.build_net_dict(net_info)
print("Networks to process:", len(net_dict))

# Load user selected configuration sections and convert to API URL
table = av1c.read_mappings()
url_list = build_urls(table)

for url in url_list:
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

# Run API calls type for network type
for net in net_dict:
    # Breaks if network has more than one type
    net_name = net_dict[net]["name"]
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

# Update checkpoint inventory file with all created configs
folder_path = os.path.join(OS_CWD, "checkpoint", org_info[0])

if not os.path.exists(folder_path):
    os.makedirs(folder_path)

checkpoint = time.strftime("%Y%m%d_%H%M%S") + ".txt"
chkpnt_path = os.path.join(folder_path, checkpoint)

with open(chkpnt_path, "w") as ifp:
    for cfg_file in cfg_list:
        ifp.write(cfg_file + "\n")

elapsed_time = time.time() - start_time
print("Script executed in", "{:.2f}".format(elapsed_time), "seconds")
print("List of config files located at\n", chkpnt_path)
# Script execution takes around 120 seconds
