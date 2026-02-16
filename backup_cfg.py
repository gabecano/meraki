import json
import os
import time

from tools import api_v2_common as ac

# new meraki backup script that leverages version 1 of the API
VERSION = "4.1"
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
net_dict = {}
ORG_NAME = ""
dev_url = ""

PRODUCT_PREFIX_MAP = {
    "MR": "wireless",
    "MS": "switch",
    "MX": "appliance",
    "MG": "cellularGateway",
    "MV": "camera",
    "MT": "sensor",
    "Z": "appliance",
    "GX": "wirelessController",
    "VM": "appliance",
}


def build_urls(TABLE):
    """Receive a list of lists then construct URLs that will be accessed.
    Will need to be updated as the API evolves.
    Opportunity for async, multithreading here"""
    # TODO: Implement async or multithreading to optimize URL construction
    url_list = []
    for urn_parts in TABLE:
        url_candidate = BASE_URL
        for urn_str in urn_parts:
            url_candidate += "/" + urn_str
        url_list.append(url_candidate.rstrip())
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
    parse_serial_urls(app_serial_url, NET_ID, {"appliance"})
    vc_url = BASE_URL + "/networks/" + NET_ID + "/appliance/vlans/settings"
    vlan_status = ac.get_api(vc_url)
    if vlan_status["vlansEnabled"]:
        process_vlans(NET_ID)
    file_path = ac.get_filepath(os.path.join(ORG_NAME, NET_NAME), "appliances", ".json")
    write_reset_dict(NET_ID, NET_NAME, file_path)


def write_reset_dict(NET_ID, NET_NAME, file_path):
    """Save configuration data to a file for network
    Combined networks need to save the config separately"""
    with open(file_path, "w", encoding="utf-8") as jf:
        json.dump(net_dict[NET_ID], jf, ensure_ascii=False, indent=4)
    # Document new config file in inventory
    cfg_list.append(file_path)
    net_type_list = net_dict[NET_ID]["type"]
    net_dict[NET_ID] = {"name": NET_NAME, "type": net_type_list}


def process_switch(NET_ID, NET_NAME):
    """
    Gather configuration on switches in a network
    """
    parse_net_urls(switch_urls, NET_ID)
    parse_serial_urls(sw_serial_url, NET_ID, {"switch"})
    file_path = ac.get_filepath(os.path.join(ORG_NAME, NET_NAME), "switches", ".json")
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
    parse_serial_urls(ap_serial_url, NET_ID, {"wireless"})
    process_ssids(NET_ID)
    file_path = ac.get_filepath(os.path.join(ORG_NAME, NET_NAME), "wireless", ".json")
    write_reset_dict(NET_ID, NET_NAME, file_path)


def parse_net_urls(URL_LIST, NET_ID):
    """Accepts a URL list and populates in Meraki network ID
    Calls API against that network ID for all URLs
    Update data net_dict data structure"""
    # This function is highly utilized and should be optimized
    for url in URL_LIST:
        new_url = url.replace("networkId", NET_ID)
        process_net_url(NET_ID, new_url)


def parse_org_urls(URL_LIST, ORG_ID):
    """Accepts a URL list and populates in Meraki org ID"""
    for url in URL_LIST:
        new_url = url.replace("orgId", ORG_ID)
        process_org_url(new_url)


def parse_serial_urls(URL_LIST, NET_ID, allowed_product_types=None):
    """
    Accepts a URL list and serial number list
    Calls API against list of serial numbers for all URLs
    Update data net_dict data structure
    """
    serial_nums = []
    serial_data = ac.get_api(dev_url)
    url_suffix = dev_url.removeprefix(BASE_URL)

    if allowed_product_types is None:
        filtered_devices = serial_data
    else:
        if isinstance(allowed_product_types, str):
            allowed_types = {allowed_product_types}
        else:
            allowed_types = set(allowed_product_types)
        network_types = net_dict.get(NET_ID, {}).get("type", [])
        single_type_network = len(network_types) == 1
        filtered_devices = []
        for ele in serial_data:
            product_type = ele.get("productType") or infer_product_type(ele)
            if product_type in allowed_types:
                filtered_devices.append(ele)
            elif product_type is None and single_type_network:
                filtered_devices.append(ele)

    net_dict[NET_ID][url_suffix] = filtered_devices
    for ele in filtered_devices:
        serial_nums.append(ele["serial"])
        print("\t", ele["name"])
    # This function is highly utilized and should be optimized
    for url in URL_LIST:
        for ser in serial_nums:
            new_url = url.replace("serial", ser)
            json_data = ac.get_api(new_url)
            url_suffix = new_url.removeprefix(BASE_URL)
            net_dict[NET_ID][url_suffix] = json_data


def infer_product_type(device):
    """Infer Meraki product type for devices missing the productType field."""
    model = device.get("model")
    if not model:
        return None

    model_upper = model.upper()
    for prefix, product_type in PRODUCT_PREFIX_MAP.items():
        if model_upper.startswith(prefix):
            return product_type

    return None


def process_net_url(NET_ID, URL):
    """Accepts a single NET_ID and URL
    Calls API endpoint for that URL
    Update data net_dict data structure"""
    json_data = ac.get_api(URL)
    url_suffix = URL.removeprefix(BASE_URL)
    net_dict[NET_ID][url_suffix] = json_data


def process_org_url(URL):
    """Accepts a single org URL
    Calls API endpoint for that URL
    Update data net_dict data structure"""
    json_data = ac.get_api(URL)
    url_suffix = URL.removeprefix(BASE_URL)
    org_dict[url_suffix] = json_data


def main():
    # Start main
    global dev_url, net_dict, ORG_NAME
    start_time = time.time()
    print("Script Version", VERSION)

    # Collect network information from orgs
    my_orgs = ac.get_api(ac.ORG_URL)
    org_info = ac.select_org(my_orgs)
    ORG_NAME = org_info[0]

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
            else:
                wireless_urls.append(url)

    # Collect network information from prod org
    net_info = ac.get_org_nets(org_info)
    parse_org_urls(org_urls, org_info[1])

    # Save organization-level network information under <ORG_NAME>/networks
    file_path = ac.get_filepath(ORG_NAME, "networks", ".json")
    with open(file_path, "w", encoding="utf-8") as jf:
        merged_data = {"net_info": net_info, "org_dict": org_dict}
        json.dump(merged_data, jf, ensure_ascii=False, indent=4)
    cfg_list.append(file_path)

    net_dict = ac.build_net_dict(net_info)
    print("Networks to process:", len(net_dict))

    # Run API calls type for network type
    for net in net_dict:
        net_name = net_dict[net]["name"]
        dev_url = BASE_URL + "/networks/" + net + "/devices"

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
    file_path = ac.get_filepath(ORG_NAME, "checkpoint", ".txt")
    with open(file_path, "w") as ifp:
        for cfg_file in cfg_list:
            cfg_size = os.path.getsize(cfg_file)
            MIN_CFG_SIZE = 500  # size in bytes
            MAX_CFG_SIZE = 1000000  # size in bytes
            if not (MIN_CFG_SIZE <= cfg_size <= MAX_CFG_SIZE):
                print(f"Warning: {cfg_file} size is: {cfg_size} bytes")
            hr_cfg_size = "{:.1f}".format(cfg_size / 1000)
            out_line = cfg_file + ", " + str(hr_cfg_size) + " kB\n"
            ifp.write(out_line)

    elapsed_time = time.time() - start_time
    print("Script executed in", "{:.1f}".format(elapsed_time), "seconds")
    print("List of config files located at\n", file_path)
    print("Script complete")


if __name__ == "__main__":
    main()
