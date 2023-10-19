from tools import excelhelper
from tools import api_v1_common as av1c
import requests
import json

OS_API_KEY = av1c.get_api_key()
BASE_URL = av1c.BASE_URL
filename = "SAMPLE_EVENTS"

url = (
    BASE_URL
    + "/networks/N_664280945037232685"
    + "/events?includedEventTypes[]=association"
)


headers = {
    "Content-Type": "application/json",
    "Accept": "application/json",
    "X-Cisco-Meraki-API-Key": OS_API_KEY,
}

response = requests.request("GET", url, headers=headers, data=None)
json_resp = json.dumps(response.json(), indent=4)
print(response)
print(json_resp)

sheet = "vSphere Info"
row = 1
header = ["Full Username", "Date", "Event", "EXAMPLE"]

excelhelper.write_row(header, sheet, filename, row)
