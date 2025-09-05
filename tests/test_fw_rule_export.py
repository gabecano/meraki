import os
import sys

sys.path.insert(
    0,
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..")),
)

import fw_rule_export as fw  # noqa: E402


def test_process_acls(monkeypatch):
    calls = []

    def fake_write_row(row, sheet, prefix, index):
        calls.append((row, sheet, prefix, index))

    monkeypatch.setattr(fw.excelhelper, "write_row", fake_write_row)
    monkeypatch.setattr(fw, "file_prefix", "test")

    acl_set = {
        "rules": [
            {
                "comment": "Test rule",
                "policy": "deny",
                "ipVersion": "ipv4",
                "protocol": "tcp",
                "srcCidr": "10.0.0.0/24",
                "srcPort": "any",
                "dstCidr": "192.168.0.0/24",
                "dstPort": "80",
                "vlan": "1",
            }
        ]
    }

    fw.process_acls("Sheet1", acl_set)

    assert calls[0][0][0] == "Comment"
    assert calls[0][1] == "Sheet1"
    assert calls[1][0][0] == "Test rule"
    assert calls[1][1] == "Sheet1"


def test_process_wireless_ruleset(monkeypatch):
    calls = []

    def fake_write_row(row, sheet, prefix, index):
        calls.append((row, sheet, prefix, index))

    monkeypatch.setattr(fw.excelhelper, "write_row", fake_write_row)
    monkeypatch.setattr(fw, "file_prefix", "test")

    ruleset = {
        "rules": [
            {
                "comment": "Wireless",
                "policy": "allow",
                "protocol": "tcp",
                "srcCidrs": ["10.0.0.0/24"],
                "srcPort": "any",
                "destCidrs": ["192.168.0.0/24"],
                "destPort": "80",
                "syslogEnabled": False,
            }
        ]
    }

    monkeypatch.setattr(fw.ac, "xlate_wireless_ruleset", lambda r, o: r)
    fw.process_wireless_ruleset(None, "Wireless", ruleset)

    assert calls[0][0][0] == "Rule Name"
    assert calls[1][0][0] == "Wireless"


def test_collect_wireless_rules_skips_disabled(monkeypatch):
    """Disabled SSIDs should not trigger rule collection."""

    def fake_get_ssids(net_id):
        return [
            {"number": 1, "name": "Enabled", "enabled": True},
            {"number": 2, "name": "Disabled", "enabled": False},
            {"number": 3, "name": "Missing"},
        ]

    called_rulesets = []

    def fake_get_ruleset(net_id, num):
        called_rulesets.append(num)
        return {}

    called_process = []

    def fake_process(org_info, sheet, ruleset):
        called_process.append(sheet)

    monkeypatch.setattr(fw.ac, "get_wireless_ssids", fake_get_ssids)
    monkeypatch.setattr(fw.ac, "get_wireless_ruleset", fake_get_ruleset)
    monkeypatch.setattr(fw, "process_wireless_ruleset", fake_process)

    fw.collect_wireless_rules(None, "N1", "Net")

    assert called_rulesets == [1]
    assert called_process == ["Net Enabled"]


def test_get_ruleset_folder_creates(tmp_path, monkeypatch):
    monkeypatch.setattr(fw, "OS_CWD", str(tmp_path))
    folder = fw.get_ruleset_folder("Org")
    assert folder == os.path.join(str(tmp_path), "Org", "rulesets")
    assert os.path.isdir(folder)


def test_filter_collected_rules_resolves_groups(tmp_path, monkeypatch):
    terms = tmp_path / "terms.txt"
    terms.write_text("10.0.0.5\n")
    rules = [
        {
            "networkId": "N1",
            "rule_type": "appliance",
            "srcCidr": "GRP(1)",
            "destCidr": "any",
        }
    ]
    monkeypatch.setattr(fw, "ALL_RULES", rules)
    policy_hash = {
        "objects": {"OBJ(1)": ["obj1", "10.0.0.0/24"]},
        "groups": {"GRP(1)": ["grp1", ["1"]]},
    }
    matched, objs, grps = fw.filter_collected_rules(policy_hash, str(terms))
    assert len(matched) == 1
    assert "OBJ(1)" in objs
    assert grps["GRP(1)"]["objectIds"] == ["OBJ(1)"]
