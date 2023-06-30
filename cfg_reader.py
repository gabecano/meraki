# Read the stored Json files collected by the backup process
# Depends on backup_api_v1.py to collect configurations from Dashboard

import os

OS_CWD = os.getcwd()
FILECOUNT = 5
CFG_LENGTH = 4


def verify_checkpoint(CHECKPOINT):
    """
    Read checkpoint file and verify all included config files exist.
    Read config files and verify they have substantial configuration
    CHECKPOINT: string with filename and extension
    """
    missing_files = []
    valid_checkpoint = True
    cp_file = os.path.join(OS_CWD, "checkpoint", CHECKPOINT)

    # Verify checkpoint file and contents look correct
    try:
        with open(cp_file, "r") as cpfp:
            inv_list = cpfp.readlines()
    except FileNotFoundError:
        print("Could not find checkpoint file")
        print(cp_file)
        valid_checkpoint = False
    else:
        # Include override logic here for partial checkpoints later
        # e.g. if checkpoint is for only a single network
        # All cfg files exist and look correct
        for file in inv_list:
            # filename in txt file has newline termination
            sfile = file.rstrip()
            try:
                with open(sfile, "r") as cf:
                    contents = cf.readlines()
                    # Discrete entries in config dictionary
                    if len(contents) < CFG_LENGTH:
                        print("This file is too small")
                        valid_checkpoint = False
            except FileNotFoundError:
                # Collected here but printed later
                missing_files.append(file)
                valid_checkpoint = False
        if len(inv_list) > FILECOUNT:
            print("Checkpoint references", len(inv_list), "config files")
        else:
            print("ERROR: Checkpoint contains too few files")
            valid_checkpoint = False

    if len(missing_files) > 0:
        print("Couldn't locate these config files")
        for file in missing_files:
            print(file.rstrip())

    return valid_checkpoint


# Print 10 most recent checkpoints
print("Most recent checkpoints")
cp_dir = os.path.join(OS_CWD, "checkpoint")
cp_list = os.listdir(cp_dir)

for cp in cp_list[:10]:
    print(cp)

filename = input("Enter checkpoint name:")
print("Verifying checkpoint file...")
verify_checkpoint(filename)
