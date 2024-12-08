# new meraki backup script that leverages version 1 of the API
from tools import api_v2_common as ac
import os
import time

VERSION = 1.0
OS_API_KEY = ac.OS_API_KEY
OS_CWD = os.getcwd()
BASE_URL = ac.BASE_URL

start_time = time.time()
print("Script Version", VERSION)

# Collect network information from orgs
my_orgs = ac.get_api(ac.ORG_URL)
org_info = ac.select_org(my_orgs)

# Collect network information from prod org
net_info = ac.get_org_nets(org_info)
net_dict = ac.build_net_dict(net_info)
print("Networks to process:", len(net_dict))

for net in net_dict:
    net_name = net_dict[net]["name"]
    ruleset = ac.get_ruleset(net, net_name)
    hr_ruleset = ac.xlate_ruleset(ruleset, org_info)
    print(hr_ruleset)


# print(net_dict)
elapsed_time = time.time() - start_time
print("Script executed in", "{:.2f}".format(elapsed_time), "seconds")
# Script execution takes around 120 seconds
