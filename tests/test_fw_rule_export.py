import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import fw_rule_export as fw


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

