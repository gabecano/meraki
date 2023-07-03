# Read the stored Json files collected by the backup process
# Depends on backup_api_v1.py to collect configurations from Dashboard

import os

OS_CWD = os.getcwd()
FILECOUNT = 5
CFG_LENGTH = 4


def verify_cfg_files(CFG_LIST):
    """
    Iterate through a list of config files.
    Validate existence and length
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
                print("This file is too small")
                print(sfile)
                bad_cfgs.append(sfile)
            cf.close()

    return bad_cfgs


def verify_checkpoint(CHECKPOINT):
    """
    CHECKPOINT: string with filename and extension
    """
    cp_file = os.path.join(OS_CWD, "checkpoint", CHECKPOINT)
    # Verify checkpoint file exists
    try:
        cpfp = open(cp_file, "r")
    except FileNotFoundError:
        print("Could not find checkpoint file.")
        print(cp_file)
    else:
        inv_list = cpfp.readlines()
        bad_files = verify_cfg_files(inv_list)
        # Override logic here for partial checkpoints later
        if len(inv_list) < FILECOUNT:
            print("ERROR: Checkpoint contains too few files")
        elif len(bad_files) > 0:
            print("Couldn't open config file(s)")
            for file in bad_files:
                print(file)
        else:
            print(len(inv_list), "files in checkpoint verified")
            return inv_list


def load_cfg_file(FILEPATH):
    """
    Read cfg file from disk.  Convert to API format
    HTTP PUT to API???
    """

    FILEPATH
    with open(FILEPATH, "r") as cf:
        contents = cf.readlines()
        # Strip newlines at end of file here
        print(contents)


# Print 10 most recent checkpoints
print("Most recent checkpoints")
cp_dir = os.path.join(OS_CWD, "checkpoint")
cp_list = os.listdir(cp_dir)

for cp in cp_list[:10]:
    print(cp)

filename = input("Enter checkpoint name:")
print("Verifying checkpoint file...")
verify_checkpoint(filename)
