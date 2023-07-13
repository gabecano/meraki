import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()

print(OS_API_KEY)
url = "https://api.meraki.com/api/v1/networks/L_828099381482752552/appliance/trafficShaping/uplinkBandwidth"

payload = {'bandwidthLimits': {'wan1': {'limitUp': 1000000,
                                        'limitDown': 1000000}, 'cellular': {'limitUp': None, 'limitDown': None}}}

json_payload = json.dumps(payload, indent=4)

headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Cisco-Meraki-API-Key": OS_API_KEY,
}

response = requests.request("PUT", url, headers=headers, data=json_payload)
json_resp = response.json()
print(response)
print(json_resp)
