from meraki_sdk.meraki_sdk_client import MerakiSdkClient

ORG_NAME = "Signature Performance"
# org_id = "611764"


def create_session(API_KEY):
    """
        INPUT: API key
        OUTPUT: Custom class API session
    """
    meraki_session = MerakiSdkClient(API_KEY)
    return meraki_session


def get_org_dict(MERAKI_SESSION):
    org_id = "UNAVAILABLE"
    result = MERAKI_SESSION.organizations.get_organizations()
    for row in result:
        if row['name'] == ORG_NAME:
            org_id = row['id']

    org_dict = {"organization_id": org_id}
    return org_dict


def trim_dead_nets(NET_DICT):
    """
        INPUT: networks dictionary from sdk
        OUTPUT: list of active network ids
    """
    active_nets = []
    for entry in NET_DICT:
        net_name = entry['name']
        net_id = entry['id']
        # First character of z denotes a backup network
        if net_name[0] not in ['z', 'Z']:
            active_nets.append(net_id)

    act_net_count = len(active_nets)
    print("Found", act_net_count, "Meraki Networks")
    return active_nets


def trim_dead_devs(NET_LIST, DEV_DICT):
    """
        INPUT: active networks list
        OUTPUT: active device dictionary
    """
    active_devs = {}
    for entry in DEV_DICT:
        name = entry['name']
        mac = entry['mac']
        # SNMP stored name prepends Meraki...
        model = 'Meraki ' + entry['model']
        serial = entry['serial']
        net_id = entry['networkId']
        # Switches and APs
        try:
            ip = entry['lanIp']
        # MX or other
        except KeyError:
            ip = entry['wan1Ip']
        if net_id in NET_LIST:
            active_devs[name] = [ip, mac, model, serial]

    act_dev_count = len(active_devs.keys())
    print("Found", act_dev_count, "Meraki Devices")
    return active_devs


def collect_info(API_KEY):
    """
        INPUT: networks dictionary from sdk
        OUTPUT: custom dictionary {dev_name : [mac, model...etc]}
    """
    dev_dict = {}
    meraki_session = create_session(API_KEY)
    org_dict = get_org_dict(meraki_session)
    all_nets = meraki_session.networks.get_organization_networks(org_dict)
    all_devs = meraki_session.devices.get_organization_devices(org_dict)
    act_nets = trim_dead_nets(all_nets)
    dev_dict = trim_dead_devs(act_nets, all_devs)

    return dev_dict
