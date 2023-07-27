import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()

print(OS_API_KEY)
url = "https://api.meraki.com/api/v1/networks/N_664280945037232685/wireless/ssids"

payload = {'bandwidthLimits': {'wan1': {'limitUp': 1000000,
                                        'limitDown': 1000000}, 'cellular': {'limitUp': None, 'limitDown': None}}}

json_payload = json.dumps(payload, indent=4)

headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Cisco-Meraki-API-Key": OS_API_KEY,
}

response = requests.request("GET", url, headers=headers, data=None)
json_resp = json.dumps(response.json(), indent=4)
print(response)
print(json_resp)


url = "https://api.meraki.com/api/v1/networks/N_664280945037232685/wireless/ssids/14"

response = requests.request("GET", url, headers=headers, data=None)
json_resp = json.dumps(response.json(), indent=4)
print(response)
print(json_resp)
