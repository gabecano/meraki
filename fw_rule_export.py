"""
Login to API and collect information about firewall rules.
Translate entries from JSON objects and IDs to a human-friendly Excel sheet.
Output rules for each network to a separate Excel sheet.
Currently does not collect Layer 7 rules.
"""

import argparse
import copy
import os
import re
import time

from tools import api_v2_common as ac
from tools import excelhelper
from tools.fw_filter import export_results, filter_ruleset, load_terms_file

VERSION = "2.1"
OS_API_KEY = ac.OS_API_KEY
OS_CWD = os.getcwd()
BASE_URL = ac.BASE_URL
VPN_URL = "/organizations/organizationId/appliance/vpn/vpnFirewallRules"

# Globals populated at runtime
file_prefix = ""
net_dict = {}

# Collected firewall rules for optional filtering
ALL_RULES = []

# When True, skip immediate Excel output and write only filtered results
FILTER_MODE = False


def build_arg_parser() -> argparse.ArgumentParser:
    """Return an argument parser for the command-line interface."""

    parser = argparse.ArgumentParser(
        description="Export Meraki firewall rules and optionally filter them",
    )
    parser.add_argument(
        "--terms", help="Path to search terms file used for filtering rules"
    )
    parser.add_argument(
        "--output",
        help="Write filtered results to a file (.json or .csv). Defaults to stdout",  # noqa: E501
    )
    parser.add_argument(
        "--networks",
        nargs="*",
        help="Optional list of network IDs to scope before filtering",
    )
    parser.add_argument(
        "--rule-types",
        nargs="*",
        help="Optional rule types (e.g. appliance, switch, wireless) to include",  # noqa: E501
    )
    return parser


def get_ruleset_folder(org_name):
    """Return path to the ruleset folder for *org_name*.

    The directory is created if it does not already exist.  If ``org_name`` is
    falsy, ``"unknown_org"`` is used instead.
    """
    if not org_name:
        org_name = "unknown_org"

    folder_path = os.path.join(OS_CWD, org_name, "rulesets")

    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    return folder_path


def process_ruleset(org_info, sheetname, ruleset):
    """
    Processes a ruleset and writes it to an Excel sheet.

    Args:
        org_info (list): Information about the organization.
        sheetname (str): The name of the Excel sheet to write to.
        ruleset (dict): The ruleset to process.

    Returns:
        None
    """

    hr_ruleset = ac.xlate_ruleset(copy.deepcopy(ruleset), org_info)
    # Write the header row to the Excel sheet
    index = 1
    header = [
        "Rule Name",
        "Action",
        "Protocol",
        "Source",
        "Src Port",
        "Dest",
        "Dst Port",
        "Syslog",
    ]
    excelhelper.write_row(header, sheetname, file_prefix, index)
    index = 2
    for entry in hr_ruleset["rules"]:
        row = []
        row.append(entry["comment"])
        row.append(entry["policy"])
        row.append(entry["protocol"])
        row.append(list_expand(entry["srcCidr"]))
        row.append(entry["srcPort"])
        row.append(list_expand(entry["destCidr"]))
        row.append(entry["destPort"])
        row.append(entry["syslogEnabled"])
        excelhelper.write_row(row, sheetname, file_prefix, index)
        index += 1


def list_expand(entry):
    if isinstance(entry, list):
        cell = ",".join(str(e) for e in entry)
        return cell
    else:
        return entry


def sanitize_sheetname(name):
    # Remove invalid characters: : \ / ? * [ ]
    name = re.sub(r"[:\\/?*\[\]]", "_", name)
    # Limit to 31 characters (Excel sheet name limit)
    return name[:31]


def collect_appliance_rules(org_info, net_id, net_name):
    """Gather appliance firewall rules for a network"""
    sheetname = sanitize_sheetname(net_name) + " Layer 3 Rules"
    print("Processing", net_name, "Layer 3 Rules")
    ruleset = ac.get_ruleset_l3(net_id)
    for rule in ruleset.get("rules", []):
        rule_copy = rule.copy()
        rule_copy.setdefault("networkId", net_id)
        rule_copy.setdefault("network", net_name)
        rule_copy.setdefault("rule_type", "appliance")
        ALL_RULES.append(rule_copy)
    if not FILTER_MODE:
        process_ruleset(org_info, sheetname, ruleset)


def process_acls(sheetname, acl_set):
    """Write switch ACLs to an Excel sheet"""

    index = 1
    header = [
        "Comment",
        "Policy",
        "IP Version",
        "Protocol",
        "Source",
        "Src Port",
        "Dest",
        "Dst Port",
        "VLAN",
    ]
    excelhelper.write_row(header, sheetname, file_prefix, index)
    index = 2

    for entry in acl_set.get("rules", []):
        row = [
            entry.get("comment"),
            entry.get("policy"),
            entry.get("ipVersion"),
            entry.get("protocol"),
            entry.get("srcCidr"),
            entry.get("srcPort"),
            entry.get("dstCidr"),
            entry.get("dstPort"),
            entry.get("vlan"),
        ]
        excelhelper.write_row(row, sheetname, file_prefix, index)
        index += 1


def process_wireless_ruleset(org_info, sheetname, ruleset):
    """Write wireless firewall rules to an Excel sheet"""

    hr_ruleset = ac.xlate_wireless_ruleset(copy.deepcopy(ruleset), org_info)
    index = 1
    header = [
        "Rule Name",
        "Action",
        "Protocol",
        "Source",
        "Src Port",
        "Dest",
        "Dst Port",
        "Syslog",
    ]
    excelhelper.write_row(header, sheetname, file_prefix, index)
    index = 2

    for entry in hr_ruleset.get("rules", []):
        row = [
            entry.get("comment"),
            entry.get("policy"),
            entry.get("protocol"),
            list_expand(entry.get("srcCidr")),
            entry.get("srcPort") or entry.get("srcPorts"),
            list_expand(entry.get("destCidr")),
            entry.get("destPort") or entry.get("destPorts"),
            entry.get("syslogEnabled"),
        ]
        excelhelper.write_row(row, sheetname, file_prefix, index)
        index += 1


def collect_switch_acls(org_info, net_id, net_name):
    """Gather switch ACLs for a network"""
    sheetname = sanitize_sheetname(net_name + " Switch ACLs")
    print("Processing", net_name, "Switch ACLs")
    acl_set = ac.get_switch_acls(net_id)
    for rule in acl_set.get("rules", []):
        rule_copy = rule.copy()
        rule_copy.setdefault("networkId", net_id)
        rule_copy.setdefault("network", net_name)
        rule_copy.setdefault("rule_type", "switch")
        ALL_RULES.append(rule_copy)
    if not FILTER_MODE:
        process_acls(sheetname, acl_set)


def collect_wireless_rules(org_info, net_id, net_name):
    """Gather wireless firewall rules for each SSID in a network"""
    ssids = ac.get_wireless_ssids(net_id)
    for ssid in ssids:
        num = ssid.get("number")
        if num is None:
            continue
        if not ssid.get("enabled", False):
            continue
        ssid_name = ssid.get("name", f"SSID {num}")
        sheetname = sanitize_sheetname(f"{net_name} {ssid_name}")
        print("Processing", net_name, "SSID", ssid_name)
        ruleset = ac.get_wireless_ruleset(net_id, num)
        for rule in ruleset.get("rules", []):
            rule_copy = rule.copy()
            rule_copy.setdefault("networkId", net_id)
            rule_copy.setdefault("network", net_name)
            rule_copy.setdefault("rule_type", "wireless")
            rule_copy.setdefault("ssid", ssid_name)
            ALL_RULES.append(rule_copy)
        if not FILTER_MODE:
            process_wireless_ruleset(org_info, sheetname, ruleset)


def filter_collected_rules(
    policy_hash,
    terms_file: str,
    networks=None,
    rule_types=None,
    output: str | None = None,
):
    """Filter the collected firewall rules and export the results."""

    ip_terms, str_terms = load_terms_file(terms_file)
    obj_hash = policy_hash.get("objects", {})
    grp_hash = policy_hash.get("groups", {})

    objects = {
        key: {"id": key[4:-1], "name": val[0], "cidr": val[1]}
        for key, val in obj_hash.items()
    }
    groups = {
        key: {
            "id": key[4:-1],
            "name": val[0],
            "objectIds": [f"OBJ({obj})" for obj in val[1]],
        }
        for key, val in grp_hash.items()
    }

    matched, objs, grps = filter_ruleset(
        ALL_RULES,
        objects,
        groups,
        ip_terms,
        str_terms,
        networks=networks,
        rule_types=rule_types,
    )
    if output:
        export_results(matched, objs, grps, output)
    return matched, objs, grps


def write_filtered_excel(org_info, matched_rules, objs, grps):
    """Write filtered *matched_rules* and related objects/groups to Excel."""

    # Group rules by network and type (and SSID for wireless)
    grouped = {}
    for rule in matched_rules:
        net_id = rule.get("networkId")
        rtype = rule.get("rule_type")
        if rtype == "wireless":
            key = (net_id, rtype, rule.get("ssid"))
        else:
            key = (net_id, rtype)
        grouped.setdefault(key, []).append(rule)

    for key, rules in grouped.items():
        if len(key) == 3:
            net_id, rtype, ssid_name = key
        else:
            net_id, rtype = key
            ssid_name = None
        net_name = net_dict.get(net_id, {}).get("name", str(net_id))
        if rtype == "appliance":
            sheet = sanitize_sheetname(net_name) + " Layer 3 Rules"
            process_ruleset(org_info, sheet, {"rules": rules})
        elif rtype == "switch":
            sheet = sanitize_sheetname(net_name + " Switch ACLs")
            process_acls(sheet, {"rules": rules})
        elif rtype == "wireless":
            sheet = sanitize_sheetname(f"{net_name} {ssid_name}")
            process_wireless_ruleset(org_info, sheet, {"rules": rules})
        elif rtype == "vpn":
            sheet = "VPN Rules"
            process_ruleset(org_info, sheet, {"rules": rules})

    # Write filtered policy objects
    index = 1
    sheet = "Policy Objects"
    header = ["Object ID", "Name", "Value"]
    excelhelper.write_row(header, sheet, file_prefix, index)
    index += 1
    for obj_id, obj in objs.items():
        row = [obj_id, obj.get("name"), obj.get("cidr")]
        excelhelper.write_row(row, sheet, file_prefix, index)
        index += 1

    # Write filtered policy groups
    index = 1
    sheet = "Policy Groups"
    header = ["Group ID", "Name", "Value"]
    excelhelper.write_row(header, sheet, file_prefix, index)
    index += 1
    for grp_id, grp in grps.items():
        hr_objs = []
        for obj_id in grp.get("objectIds", []):
            obj = objs.get(obj_id)
            hr_objs.append(obj.get("name") if obj else obj_id)
        cell = ",".join(str(o) for o in hr_objs)
        row = [grp_id, grp.get("name"), cell]
        excelhelper.write_row(row, sheet, file_prefix, index)
        index += 1


def main(argv=None):
    global file_prefix, net_dict, FILTER_MODE
    args = build_arg_parser().parse_args(argv)
    FILTER_MODE = bool(args.terms)
    start_time = time.time()
    print("Script Version", VERSION)

    # Collect network information from orgs
    my_orgs = ac.get_api(ac.ORG_URL)
    org_info = ac.select_org(my_orgs)

    filename = time.strftime("%Y%m%d_%H%M%S")
    folder_path = get_ruleset_folder(org_info[0])

    # Define the file prefix for the Excel file (.xlsx added later)
    file_prefix = os.path.join(folder_path, filename)

    if args.output and args.output.lower().endswith(".xlsx"):
        file_prefix = os.path.splitext(os.path.abspath(args.output))[0]

    # Collect network information from the production organization
    net_info = ac.get_org_nets(org_info)
    net_dict = ac.build_net_dict(net_info)

    # Process each network in the org
    for net in net_dict:
        net_name = net_dict[net]["name"]
        net_type = net_dict[net]["type"]

        if "appliance" in net_type:
            collect_appliance_rules(org_info, net, net_name)
        if "switch" in net_type:
            collect_switch_acls(org_info, net, net_name)
        if "wireless" in net_type:
            collect_wireless_rules(org_info, net, net_name)

    # Collect and process VPN Rules
    new_url = VPN_URL.replace("organizationId", org_info[1])
    vpn_ruleset = ac.get_api(BASE_URL + new_url)
    if FILTER_MODE:
        for rule in vpn_ruleset.get("rules", []):
            rule_copy = rule.copy()
            rule_copy.setdefault("networkId", "vpn")
            rule_copy.setdefault("network", "VPN")
            rule_copy.setdefault("rule_type", "vpn")
            ALL_RULES.append(rule_copy)
    else:
        process_ruleset(org_info, "VPN Rules", vpn_ruleset)

    # Start collecting policy object and group info
    policy_hash = ac.build_obj_hash(org_info)

    if FILTER_MODE:
        export_path = (
            None
            if args.output and args.output.lower().endswith(".xlsx")
            else args.output
        )
        matched, objs, grps = filter_collected_rules(
            policy_hash,
            args.terms,
            networks=args.networks,
            rule_types=args.rule_types,
            output=export_path,
        )
        write_filtered_excel(org_info, matched, objs, grps)
    else:
        # Output Object Hash
        index = 1
        sheet = "Policy Objects"
        header = ["Object ID", "Name", "Value"]
        excelhelper.write_row(header, sheet, file_prefix, index)
        obj_hash = policy_hash["objects"]
        index += 1

        # Write each object to the Excel sheet
        for obj in obj_hash:
            row = [obj, obj_hash[obj][0], obj_hash[obj][1]]
            excelhelper.write_row(row, sheet, file_prefix, index)
            index += 1

        # Output Group Hash
        index = 1
        sheet = "Policy Groups"
        header = ["Group ID", "Name", "Value"]
        excelhelper.write_row(header, sheet, file_prefix, index)
        grp_hash = policy_hash["groups"]
        index += 1

        # Write each group to the Excel sheet
        for grp in grp_hash:
            obj_ids = grp_hash[grp][1]
            hr_objs = []
            for obj_id in obj_ids:
                obj_key = "OBJ(" + obj_id + ")"
                try:
                    # 0 for Name, 1 for cidr
                    hr_objs.append(obj_hash[obj_key][0])
                except KeyError:
                    hr_objs.append(obj_key)
            cell = ",".join(str(obj) for obj in hr_objs)
            row = [grp, grp_hash[grp][0], cell]
            excelhelper.write_row(row, sheet, file_prefix, index)
            index += 1

    elapsed_time = time.time() - start_time
    print("Script executed in", "{:.2f}".format(elapsed_time), "seconds")
    file_path = os.path.abspath(file_prefix + ".xlsx")
    print("Create file", file_path)


if __name__ == "__main__":
    main()
