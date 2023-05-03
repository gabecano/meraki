import meraki
import os

# Use this syntax to set the enviroment variables in Windows PowerShell
# $env:TEMP_API_KEY='API_KEY_GOES_HERE'

OS_API_KEY = os.getenv('TEMP_API_KEY')

dashboard = meraki.DashboardAPI(OS_API_KEY)

# Returns JSON payload and outputs some HTTPS status codes
my_orgs = dashboard.organizations.getOrganizations()

print(my_orgs)

