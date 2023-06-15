#!python

import data.sample_gps as sgps


BASE_URL = "https://api.meraki.com/api/v1"
FULL_URL = BASE_URL + "/networks/networkiD/bogus/settings"

for policy in sgps.gp2:
    # print(policy['name'])
    print("Policy", policy.keys())

    # print(policy['firewallAndTrafficShaping']['settings'])
    print("\tContent Filtering:", policy["contentFiltering"].keys())
    print("\t\tAllowedURL", policy["contentFiltering"]["allowedUrlPatterns"])

sample_dict = policy["contentFiltering"]["allowedUrlPatterns"]
url_suffix = FULL_URL.removeprefix(BASE_URL)

print(url_suffix)
