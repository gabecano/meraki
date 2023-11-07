from tools import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
ORG_ID = 933359
user_db = {}


my_orgs = av1c.get_api(av1c.ORG_URL)
org_info = av1c.select_org(my_orgs)
net_info = av1c.process_org(org_info)
net_dict = av1c.build_net_dict(net_info)

for key in net_dict:
    NET_ID = key
    net_name = net_dict[NET_ID]["name"]
    dev_url = BASE_URL + "/networks/NET_ID/clients?perPage=3"
    url = dev_url.replace("NET_ID", NET_ID)

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "X-Cisco-Meraki-API-Key": OS_API_KEY,
    }

    response = requests.request("GET", url, headers=headers, data=None)
    data = response.json()
    json_resp = json.dumps(response.json(), indent=4)
    # Header Response
    # print(response)
    print("there are", len(data), "entries in network", net_name)

    # Make sure at least some devices are found
    for dev in data:
        if dev["user"] is None:
            continue
        else:
            print(dev["user"])
        print(json.dumps(dev, indent=4))
