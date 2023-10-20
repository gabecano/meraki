from tools import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
ORG_ID = 933359

org_url = BASE_URL + "/organizations"
nets_url = BASE_URL + "/organizations/933359/networks"


headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Cisco-Meraki-API-Key": OS_API_KEY,
}

response = requests.request("GET", nets_url, headers=headers, data=None)
json_resp = json.dumps(response.json(), indent=4)
print(response)
print(json_resp)
