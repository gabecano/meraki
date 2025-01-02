# Login to API and collect information about firewall rules
# Translate entries from JSON objects and IDs to human friendly excel sheet
# Output rules for each network to a separte excel sheet
# Currently does not collect Layer 7 rules
from tools import api_v2_common as ac
from tools import excelhelper
import os
import time

VERSION = 1.2
OS_API_KEY = ac.OS_API_KEY
OS_CWD = os.getcwd()
BASE_URL = ac.BASE_URL
VPN_URL = "/organizations/organizationId/appliance/vpn/vpnFirewallRules"

start_time = time.time()
print("Script Version", VERSION)

# Collect network information from orgs
my_orgs = ac.get_api(ac.ORG_URL)
org_info = ac.select_org(my_orgs)

filename = time.strftime("%Y%m%d_%H%M%S")
folder_path = os.path.join(OS_CWD, "rulesets", org_info[0])

# Create the folder structure if needed
if not os.path.exists(folder_path):
    os.makedirs(folder_path)

# Define the file path for the Excel file
file_path = os.path.join(folder_path, filename)

# Collect network information from the production organization
net_info = ac.get_org_nets(org_info)
net_dict = ac.build_net_dict(net_info)


def process_ruleset(org_info, sheetname, ruleset):
    """
    Processes a ruleset and writes it to an Excel sheet.

    Args:
        org_info (list): Information about the organization.
        sheetname (str): The name of the Excel sheet to write to.
        ruleset (dict): The ruleset to process.

    Returns:
        None
    """
    hr_ruleset = ac.xlate_ruleset(ruleset, org_info)
    # Write the header row to the Excel sheet
    index = 1
    header = [
        "Rule Name",
        "Action",
        "Protocol",
        "Src Port",
        "Source",
        "Dst Port",
        "Dest",
        "Syslog",
    ]
    excelhelper.write_row(header, sheetname, file_path, index)
    index = 2
    for entry in hr_ruleset["rules"]:
        row = []
        for x in entry.values():
            if isinstance(x, list):
                cell = ",".join(x)
                row.append(cell)
            else:
                row.append(x)
        excelhelper.write_row(row, sheetname, file_path, index)
        index += 1


# Process each network in the org
for net in net_dict:
    net_name = net_dict[net]["name"]
    net_type = net_dict[net]["type"]

    # For switch or wireless only networks
    if "appliance" not in net_type:
        continue

    sheetname = net_name
    print("Processing", net_name)
    ruleset = ac.get_ruleset_l3(net)
    process_ruleset(org_info, sheetname, ruleset)

# Collect and process VPN Rules
new_url = VPN_URL.replace("organizationId", org_info[1])
vpn_ruleset = ac.get_api(BASE_URL + new_url)
process_ruleset(org_info, "VPN Rules", vpn_ruleset)

# Start collecting policy object and group info
policy_hash = ac.build_obj_hash(org_info)

# Output Object Hash
index = 1
sheet = "Policy Objects"
header = ["Object ID", "Name", "Value"]
excelhelper.write_row(header, sheet, file_path, index)
obj_hash = policy_hash["objects"]
index += 1

# Write each object to the Excel sheet
for obj in obj_hash:
    row = [obj, obj_hash[obj][0], obj_hash[obj][1]]
    excelhelper.write_row(row, sheet, file_path, index)
    index += 1

# Output Group Hash
index = 1
sheet = "Policy Groups"
header = ["Group ID", "Name", "Value"]
excelhelper.write_row(header, sheet, file_path, index)
grp_hash = policy_hash["groups"]
index += 1

# Write each group to the Excel sheet
for grp in grp_hash:
    obj_ids = grp_hash[grp][1]
    hr_objs = []
    for id in obj_ids:
        id = "OBJ(" + id + ")"
        try:
            # 0 for Name, 1 for cidr
            hr_objs.append(obj_hash[id][0])
        except KeyError:
            hr_objs.append(id)
    cell = ",".join(hr_objs)
    row = [grp, grp_hash[grp][0], cell]
    excelhelper.write_row(row, sheet, file_path, index)
    index += 1

elapsed_time = time.time() - start_time
print("Script executed in", "{:.2f}".format(elapsed_time), "seconds")
print("Create file", file_path)
