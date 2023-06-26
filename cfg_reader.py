# Read the stored Json files collected by the backup process
# Depends on backup_api_v1.py to collect configurations from Dashboard

import os

OS_CWD = os.getcwd()

# Open file and print list of contents
folder_path = os.path.join(OS_CWD, "inventory")
filename = "20230626_090428.txt"
inv_filepath = os.path.join(folder_path, filename)

with open(inv_filepath, "r") as ifp:
    inv_list = ifp.readlines()

for file in inv_list:
    print(file, end="")

# Open each file and print the contents
file1 = str(inv_list[0])
file1 = file1.rstrip()
print("Attempting to open file:", file1)
with open(file1, "r") as ef1:
    print(ef1.readlines())
