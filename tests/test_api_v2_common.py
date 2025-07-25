import os
import sys
import tempfile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import tools.api_v2_common as api


def test_build_net_dict():
    net_list = [
        {"id": "n1", "name": "Net1", "productTypes": ["appliance", "switch"]},
        {"id": "n2", "name": "Net2", "productTypes": ["wireless"]},
    ]
    result = api.build_net_dict(net_list)
    assert result == {
        "n1": {"name": "Net1", "type": ["appliance", "switch"]},
        "n2": {"name": "Net2", "type": ["wireless"]},
    }


def test_get_filepath(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "OS_CWD", str(tmp_path))
    path = api.get_filepath("appliance", "testnet", ".json")
    assert path.startswith(str(tmp_path))
    assert os.path.exists(os.path.dirname(path))


def test_get_filepath_nested(tmp_path, monkeypatch):
    monkeypatch.setattr(api, "OS_CWD", str(tmp_path))
    nested = os.path.join("org1", "net1")
    path = api.get_filepath(nested, "appliances", ".json")
    assert path.startswith(str(tmp_path))
    assert os.path.exists(os.path.dirname(path))


def test_xlate_entry():
    policy_hash = {
        "objects": {"OBJ(1)": ["Host1", "10.0.0.1"]},
        "groups": {"GRP(1)": ["Group1", ["OBJ(1)"]]},
    }
    field = ["OBJ(1)", "GRP(1)", "10.0.0.0/24"]
    result = api.xlate_entry(field, policy_hash)
    assert result == ["Host1", "Group1", "10.0.0.0/24"]


def test_get_switch_acls(monkeypatch):
    called = {}

    def fake_get(url):
        called["url"] = url
        return {}

    monkeypatch.setattr(api, "get_api", fake_get)
    api.get_switch_acls("123")
    assert called["url"] == api.BASE_URL + "/networks/123/switch/accessControlLists"


def test_get_wireless_ruleset(monkeypatch):
    called = {}

    def fake_get(url):
        called["url"] = url
        return {}

    monkeypatch.setattr(api, "get_api", fake_get)
    api.get_wireless_ruleset("789", 5)
    assert (
        called["url"]
        == api.BASE_URL + "/networks/789/wireless/ssids/5/firewall/l3FirewallRules"
    )


def test_xlate_wireless_ruleset(monkeypatch):
    ruleset = {
        "rules": [
            {
                "comment": "Rule",
                "policy": "allow",
                "protocol": "tcp",
                "srcCidrs": ["OBJ(1)", "10.0.0.0/24"],
                "srcPort": "any",
                "destCidrs": ["GRP(1)", "192.168.1.0/24"],
                "destPort": "80",
                "syslogEnabled": False,
            }
        ]
    }

    policy = {
        "objects": {"OBJ(1)": ["Host1", "10.0.0.1"]},
        "groups": {"GRP(1)": ["Group1", ["OBJ(1)"]]},
    }

    monkeypatch.setattr(api, "build_obj_hash", lambda x: policy)
    result = api.xlate_wireless_ruleset(ruleset, ("Org", "1"))
    rule = result["rules"][0]
    assert rule["srcCidr"] == ["Host1", "10.0.0.0/24"]
    assert rule["destCidr"] == ["Group1", "192.168.1.0/24"]

