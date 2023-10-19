from tools import excelhelper
from tools import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
filename = "SAMPLE_EVENTS"

url = BASE_URL + "/networks/N_664280945037232685" + "/events?perPage=100"


headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Cisco-Meraki-API-Key": OS_API_KEY,
}

response = requests.request("GET", url, headers=headers, data=None)
json_resp = json.dumps(response.json(), indent=4)
data = response.json()
sheet = "vSphere Info"
row_index = 1
header = ["Username", "Event", "Device Name", "EXAMPLE"]
excelhelper.write_row(header, sheet, filename, row_index)
for entry in data["events"]:
    user = entry["clientDescription"]
    event = entry["description"]
    dev_name = entry["deviceName"]
    new_row = [user, event, dev_name]
    row_index += 1
    excelhelper.write_row(new_row, sheet, filename, row_index)
