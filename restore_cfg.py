# Read the stored Json files collected by the backup process
# Depends on backup_api_v1.py to collect configurations from Dashboard
import api_v1_common as av1c
import json
import os
import time

OS_API_KEY = av1c.get_api_key()
OS_CWD = os.getcwd()
FILECOUNT = 5
CFG_LENGTH = 4
BASE_URL = av1c.BASE_URL
cfg_list = []

def validate_network(NET_NAME)
    """
    Accepts a Network Name and verifies the included network exists
    """


def verify_cfg_files(CFG_LIST):
    """
    Iterate through a list of config files to validate existence and length
    """
    bad_cfgs = []
    for file in CFG_LIST:
        # filename in txt file has newline termination
        sfile = file.rstrip()
        try:
            cf = open(sfile, "r")
        except FileNotFoundError:
            bad_cfgs.append(sfile)
        else:
            contents = cf.readlines()
            if len(contents) < CFG_LENGTH:
                bad_cfgs.append(sfile)
            cf.close()
    return bad_cfgs


def verify_checkpoint(CHECKPOINT):
    """
    CHECKPOINT: string with filename and extension
    """
    cp_file = os.path.join(cp_dir, CHECKPOINT)
    # Verify checkpoint file exists
    try:
        cpfp = open(cp_file, "r")
    except FileNotFoundError:
        print("Could not find checkpoint file.")
        print(cp_file)
        quit()
    else:
        inv_list = cpfp.readlines()
        bad_files = verify_cfg_files(inv_list)
        # Override logic here for partial checkpoints later
        if len(inv_list) < FILECOUNT:
            print("ERROR: Checkpoint contains too few files")
        elif len(bad_files) > 0:
            print("Couldn't open config file(s)")
            for file in bad_files:
                print("There was a problem with:")
                print(file)
        else:
            print(len(inv_list), "files in checkpoint verified")
            return inv_list


def verify_network(NET_INFO):
    """
    Check that the network exists and create the missing ones
    """
    net_id = NET_INFO["id"]
    net_name = NET_INFO["name"]
    print(net_name)
    # if fails create


def write_cfg_file(FILEPATH):
    """
    Read cfg file from disk.  Convert to API format
    """
    omit_fields = ["name", "type"]
    with open(FILEPATH, "r") as cf:
        json_data = json.load(cf)

    for ele in json_data:
        # Strip out initial dictionary entries
        if ele not in omit_fields:
            # write to API module
            url = BASE_URL + ele
            payload = json.dumps(json_data[ele], indent=4)
            av1c.put_api(url, payload)


# Start main
start_time = time.time()
my_orgs = av1c.get_api(av1c.ORG_URL)
org_info = av1c.select_org(my_orgs)
net_list = av1c.process_org(org_info)
cp_dir = os.path.join(OS_CWD, "checkpoint",  org_info[0])
cp_list = os.listdir(cp_dir)

new_url = av1c.ORG_URL + "/" + org_info[1] + "/networks"
net_list = av1c.get_api(new_url)
for entry in net_list:
    verify_network(entry)

print("Ten most recent checkpoints")
for cp in cp_list[:10]:
    print(cp)

filename = None
while filename not in cp_list:
    filename = input("Enter checkpoint name:")

print("Verifying checkpoint file...")
inv_list = verify_checkpoint(filename)

# Strip newline from end of config file name
for ele in inv_list:
    cfg_list.append(ele.rstrip())

for ele in cfg_list:
    # Only works for Windows OS
    folder_list = ele.split("\\")
    net_name = folder_list[-2]
    print("Processing", net_name)
    write_cfg_file(ele)

elapsed_time = time.time() - start_time
print("Script executed in", "{:.2f}".format(elapsed_time), "seconds")
# Script execution takes around 120 seconds
