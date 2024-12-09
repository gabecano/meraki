# new meraki backup script that leverages version 1 of the API
from tools import api_v2_common as ac
from tools import excelhelper
import os
import time

VERSION = 1.0
OS_API_KEY = ac.OS_API_KEY
OS_CWD = os.getcwd()
BASE_URL = ac.BASE_URL
L7_URL = "/networks/networkId/appliance/firewall/l7FirewallRules"


def get_ruleset_l7(NET_ID):
    """ Gathers ruleset JSON object and returns it for a NET_ID """
    new_url = L7_URL.replace("networkId", NET_ID)
    ruleset = ac.get_api(BASE_URL + new_url)
    return ruleset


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

# Construct the specific filename, suffix and location
file_path = os.path.join(folder_path, filename)

# Collect network information from prod org
net_info = ac.get_org_nets(org_info)
net_dict = ac.build_net_dict(net_info)

print("Networks to process:", len(net_dict))

for net in net_dict:
    net_name = net_dict[net]["name"]
    net_type = net_dict[net]["type"]
    if "appliance" not in net_type:
        continue
    sheet = net_name
    index = 1
    header = ["Rule Name", "Action", "Protocol",
              "Src Port", "Source", "Dst Port", "Dest", "Syslog"]
    excelhelper.write_row(header, sheet, file_path, index)
    index = 2
    print("Processing", net_name)
    ruleset = ac.get_ruleset_l3(net)
    hr_ruleset = ac.xlate_ruleset(ruleset, org_info)
    for entry in hr_ruleset["rules"]:
        row = []
        for x in entry.values():
            if isinstance(x, list):
                cell = ",".join(x)
                row.append(cell)
            else:
                row.append(x)
        excelhelper.write_row(row, sheet, file_path, index)
        index += 1

policy_hash = ac.build_obj_hash(org_info)

# Output Object Hash
index = 1
sheet = "Policy Objects"
header = ["Object ID", "Name", "Value"]
excelhelper.write_row(header, sheet, file_path, index)
obj_hash = policy_hash["objects"]
index += 1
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
