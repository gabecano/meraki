# Read the stored Json files collected by the backup process
# Depends on backup_api_v1.py to collect configurations from Dashboard
import api_v1_common as av1c
import json
import os
import re
import time

OS_API_KEY = av1c.get_api_key()
OS_CWD = os.getcwd()
FILECOUNT = 5
CFG_LENGTH = 4
BASE_URL = av1c.BASE_URL
cfg_list = []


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
    Returns inv_list list of full filenames of json configs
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
        cpfp.close()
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
            # Strip newline from end of config file name
            for x in range(len(inv_list)):
                inv_list[x] = inv_list[x].rstrip()
            print(len(inv_list), "files in checkpoint verified")
            return inv_list


def verify_net_names(INV_LIST):
    """
    Check that all network names exist or create the missing ones
    INV_LIST: config file that contains network information for org
    """
    with open(INV_LIST, "r") as cf:
        cp_net_info = json.load(cf)

    temp_net_dict = {}  # Stores key of net name and value of true or false
    payload = {}
    for cp_net in cp_net_info:
        temp_net_dict[cp_net["name"]] = False
        for net in net_info:
            if cp_net["name"] == net["name"]:
                temp_net_dict[cp_net["name"]] = True
    # Compare the checkpoint nets with the true/false hash table
    for net in cp_net_info:
        if not temp_net_dict[net["name"]]:
            print("Creating missing network", net["name"])
            payload["name"] = net["name"]
            payload["productTypes"] = net["productTypes"]
            payload = json.dumps(payload, indent=4)
            av1c.post_api(org_url, payload)
            print("Successfully created network", net["name"])


def verify_net_ids(INV_LIST):
    with open(INV_LIST, "r") as cf:
        cp_net_info = json.load(cf)

    temp_net_dict = {}  # Stores key of net name and value of true or false
    # payload = {}
    for cp_net in cp_net_info:
        temp_net_dict[cp_net["id"]] = False
        for net in net_info:
            if cp_net["id"] == net["id"]:
                temp_net_dict[cp_net["id"]] = True
    # Compare the checkpoint nets with the true/false hash table
    for net in cp_net_info:
        if not temp_net_dict[net["id"]]:
            print("Found a mismatched network id for", net["name"])
            update_net_id(net["name"], cp_net_info)


def update_net_id(NET_NAME, CP_NET_INFO):
    """
    Gather the net id of a network
    Update a config file with the new netid
    """
    file_to_mod = None
    for net in net_info:
        if NET_NAME == net["name"]:
            new_net_id = net["id"]

    for file in inv_list:
        if NET_NAME in file:
            file_to_mod = file
            print("Found matching config file")
            with open(file, "r") as ftm:
                content = ftm.readlines()

    r_str = new_net_id + "/"
    new_content = []
    for line in content:
        new_content.append(re.sub("._[0-9]+/", r_str, line))
    print("Updating network id in config file")
    with open(file_to_mod, "w") as ftm:
        ftm.writelines(new_content)
    print("Network id in file updated:")
    print(file_to_mod)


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
net_info = av1c.process_org(org_info)
org_url = av1c.ORG_URL + "/" + org_info[1] + "/networks"
cp_dir = os.path.join(OS_CWD, "checkpoint", org_info[0])
cp_list = os.listdir(cp_dir)

print("Ten most recent checkpoints")
for cp in cp_list[:10]:
    print(cp)

filename = None
while filename not in cp_list:
    filename = input("Enter checkpoint name:")

print("Verifying checkpoint files exist...")
inv_list = verify_checkpoint(filename)

verify_net_names(inv_list[0])
verify_net_ids(inv_list[0])

for ele in inv_list:
    # Only works for Windows OS
    folder_list = ele.split("\\")
    net_name = folder_list[-2]
    # Skip the file listing the constituent networks
    if net_name == org_info[0]:
        continue
    print("Processing", net_name)
    write_cfg_file(ele)

elapsed_time = time.time() - start_time
print("Script executed in", "{:.2f}".format(elapsed_time), "seconds")
# Script execution takes around 120 seconds
