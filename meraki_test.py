#!python

import data.sample_gps as sgps

for policy in sgps.gp2:
    # print(policy['name'])
    print('Policy', policy.keys())

    # print(policy['firewallAndTrafficShaping']['settings'])
    print('\tContent Filtering:', policy['contentFiltering'].keys())
    print('\t\tAllowedURL', policy['contentFiltering']['allowedUrlPatterns'])
    print('\t\tBlockedURL', policy['contentFiltering']['blockedUrlPatterns'])
    print('\t\tBlockedCategories',
          policy['contentFiltering']['blockedUrlCategories'])
