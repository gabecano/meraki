#!python
#

import os
import argparse
import meraki
from dotenv import load_dotenv


def get_org_id(dashboard, orgName):
    """
        This module is for the new meraki Dashboard API
    """
    result = dashboard.organizations.getOrganizations()
    for row in result:
        if row['name'] == orgName:
            return row['id']

    raise ValueError('The organization name does not exist')

def get_default_content_filter(dashboard, net_id):

    filter = dashboard.appliance.getNetworkApplianceContentFiltering(
    net_id
    )
    return filter


def get_net_gps(dashboard, net_id):
    """
        INPUT: dashboard object, net_id used by meraki
        RETURNS: gps [ list of group policy configs ]
        This function will gather all the names of the group policies
        defined in a given network.
    """
    gps = []
    net_gps = dashboard.networks.getNetworkGroupPolicies(
    net_id
    )
    for policy in net_gps:
        gps.append(policy['name'])
    return gps

def create_gp_list_union(gps):
    """
        INPUT: a candidate list of new group polices
        OUTPUT: union of candidate and existing group policies
    """
    for policy in gps:
        if policy not in all_gp_list:
            all_gp_list.append(policy)

def detect_missing_gps(gp_db):
    """
        INPUT: dict of group polices
        OUTPUT: List of missing GPS
        Check that all possible group policies exist in a network
    """
    sorted_gps = sorted(all_gp_list)
    # Meraki prevents configuring two polices w/ identical names
    for net_name in gp_db.keys():
        diff = []
        print("Checking ", net_name)
        net_list = sorted(gp_db[net_name])
        if net_list == sorted_gps:
            print("\tAll Polices Present")
            continue
        else:
            for x in sorted_gps:
                if x not in net_list:
                    diff.append(x)
            print("\tMissing ", diff)

def collect_info(my_nets):
    """
        INPUT: my_nets pulled from organization
        RETURNS: nothing
        Initial information collection for the organisation
    """
    for row in my_nets:
        net_name = row['name']
        net_id = row['id']
        if 'appliance' not in row['productTypes']:
            print("Skipping Network", net_name)
            continue

        if 'SOHO' in row['tags']:
            print("Skipping Network", net_name)
            continue

        print("Collecing info from ", net_name)
        cf_db[net_name] = get_default_content_filter(dashboard, net_id)
        gps = get_net_gps(dashboard, net_id)
        gp_db[net_name] = gps
        create_gp_list_union(gps)


load_dotenv()
load_dotenv(dotenv_path=os.path.join(os.path.expanduser("~"), ".meraki.env"))
api_key = os.getenv("x_cisco_meraki_api_key")

dashboard = meraki.DashboardAPI(
        api_key = api_key,
        output_log=False,
        print_console=False
)

parser = argparse.ArgumentParser(
    description='Backup a Meraki config to an offline file.')
parser.add_argument('orgName', help='The name of a Meraki organisation')
args = parser.parse_args()

orgid = get_org_id(dashboard, args.orgName)

# Begin data collection
myNetworks = dashboard.organizations.getOrganizationNetworks(
    orgid, total_pages='all'
)

# Hold default content filter with each network as the key
cf_db = {}
# Holds group policies with each network as the key
gp_db = {}
# Updated by create_gp_list_union()
all_gp_list = []
collect_info(myNetworks)
detect_missing_gps(gp_db)
