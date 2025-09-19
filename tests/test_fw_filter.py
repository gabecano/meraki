from ipaddress import ip_network

import pytest

from tools.fw_filter import filter_ruleset, load_terms_file


def test_load_terms_file_ipv4_and_string(tmp_path):
    terms = tmp_path / "terms.txt"
    terms.write_text("10.1.2.3\nblock\n")
    ip_terms, str_terms = load_terms_file(terms)
    assert ip_terms == [ip_network("10.1.2.3/32")]
    assert str_terms == ["block"]


def test_load_terms_file_invalid(tmp_path):
    bad = tmp_path / "bad.txt"
    bad.write_text("10.0.0.0/33\n")
    with pytest.raises(ValueError) as excinfo:
        load_terms_file(bad)
    assert "line 1" in str(excinfo.value)


def test_filter_ruleset_ip_and_scope():
    rules = [
        {
            "id": 1,
            "networkId": "N1",
            "rule_type": "Layer3",
            "comment": "allow",
            "srcCidr": "GRP(1)",
            "destCidr": "0.0.0.0/0",
        },
        {
            "id": 2,
            "networkId": "N2",
            "rule_type": "Layer3",
            "comment": "block",
            "srcCidr": "OBJ(2)",
            "destCidr": "0.0.0.0/0",
        },
    ]
    objects = {
        "OBJ(1)": {"id": "OBJ(1)", "name": "alpha", "cidr": "10.20.30.0/24"},
        "OBJ(2)": {"id": "OBJ(2)", "name": "beta", "cidr": "10.20.31.0/24"},
    }
    groups = {
        "GRP(1)": {
            "id": "GRP(1)",
            "name": "g1",
            "objectIds": ["OBJ(1)", "OBJ(2)"],
        }
    }
    ip_terms = [ip_network("10.20.30.0/24")]
    matched, objs, grps = filter_ruleset(
        rules,
        objects,
        groups,
        ip_terms,
        [],
        networks=["N1"],
        rule_types=["Layer3"],
    )
    assert [r["id"] for r in matched] == [1]
    assert set(objs) == {"OBJ(1)"}
    assert grps["GRP(1)"]["objectIds"] == ["OBJ(1)"]


def test_filter_ruleset_string_match_full_group():
    rules = [
        {
            "id": 1,
            "networkId": "N1",
            "rule_type": "Layer3",
            "comment": "Block all",
            "srcCidr": "GRP(1)",
            "destCidr": "any",
        }
    ]
    objects = {
        "OBJ(1)": {"id": "OBJ(1)", "name": "alpha", "cidr": "10.0.0.0/24"},
        "OBJ(2)": {"id": "OBJ(2)", "name": "beta", "cidr": "10.0.1.0/24"},
    }
    groups = {
        "GRP(1)": {
            "id": "GRP(1)",
            "name": "GroupOne",
            "objectIds": ["OBJ(1)", "OBJ(2)"],
        }
    }
    matched, objs, grps = filter_ruleset(
        rules, objects, groups, [], ["block"], rule_types=["Layer3"]
    )
    assert [r["id"] for r in matched] == [1]
    assert set(objs.keys()) == {"OBJ(1)", "OBJ(2)"}
    assert grps["GRP(1)"]["objectIds"] == ["OBJ(1)", "OBJ(2)"]
