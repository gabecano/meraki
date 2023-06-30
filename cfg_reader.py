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

    checkpoint = os.path.join(OS_CWD, "checkpoint", CHECKPOINT)

    # Verify checkpoint file and contents look correct
    try:
        print("Verifying checkpoint file")
        print(checkpoint)
        with open(checkpoint, "r") as ifp:
            inv_list = ifp.readlines()
    except FileNotFoundError:
        print("Could not find checkpoint file", checkpoint)
    else:
        # Include override logic here for partial checkpoints later
        # e.g. if checkpoint is for only a single network
        if len(inv_list) > FILECOUNT:
            print("Checkpoint references", len(inv_list), "config files")
        else:
            print("ERROR: Checkpoint contains too few files")

    # All cfg files exist and contain "substantial" configuration
    for file in inv_list:
        # filename in txt file has newline termination
        sfile = file.rstrip()
        try:
            with open(sfile, "r") as cf:
                contents = cf.readlines()
                # Discrete entries in config dictionary
                if len(contents) < CFG_LENGTH:
                    print("This file is too small")
        except FileNotFoundError:
            # Collected here but printed later
            missing_files.append(file)

    if len(missing_files) > 0:
        print("Couldn't locate these config files")
        for file in missing_files:
            print(file.rstrip())
        return False
    else:
        return True


# Print available checkpoints
# Prompt user for check point name
filename = "20230630_101358.txt"
verify_checkpoint(filename)
