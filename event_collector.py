from tools import excelhelper
from tools import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
filename = "SAMPLE_EVENTS"

# Need to filter here on better criteria
# https://developer.cisco.com/meraki/api-v1/get-network-events/
url = BASE_URL + "/networks/N_664280945037232685" + "/events?perPage=10"


headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Cisco-Meraki-API-Key": OS_API_KEY,
}

response = requests.request("GET", url, headers=headers, data=None)
json_resp = json.dumps(response.json(), indent=4)
data = response.json()
print(json_resp)

sheet = "Default"
row_index = 1
header = ["Timestamp", "Client", "Event", "Device Name"]
excelhelper.write_row(header, sheet, filename, row_index)

# Data processing
for entry in data["events"]:
    client_des = entry["clientDescription"]
    dev_name = entry["deviceName"]
    event = entry["description"]
    timestamp = entry["occurredAt"]
    new_row = [timestamp, client_des, event, dev_name]
    row_index += 1
    excelhelper.write_row(new_row, sheet, filename, row_index)
