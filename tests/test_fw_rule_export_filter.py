import fw_rule_export as fw


def test_arg_parser_parses():
    parser = fw.build_arg_parser()
    args = parser.parse_args(
        [
            "--terms",
            "terms.txt",
            "--output",
            "out.json",
            "--networks",
            "N1",
            "N2",
            "--rule-types",
            "appliance",
            "switch",
        ]
    )
    assert args.terms == "terms.txt"
    assert args.output == "out.json"
    assert args.networks == ["N1", "N2"]
    assert args.rule_types == ["appliance", "switch"]


def test_filter_collected_rules(monkeypatch, tmp_path):
    fw.ALL_RULES.clear()
    fw.ALL_RULES.extend(
        [
            {
                "srcCidr": "10.0.0.0/24",
                "networkId": "N1",
                "network": "Net1",
                "rule_type": "appliance",
            },
            {
                "srcCidr": "172.16.0.0/16",
                "networkId": "N2",
                "network": "Net2",
                "rule_type": "appliance",
            },
        ]
    )
    policy_hash = {"objects": {}, "groups": {}}
    terms = tmp_path / "terms.txt"
    terms.write_text("10.0.0.0/24\n")

    exported = {}

    def fake_export(rules, objects, groups, output=None):
        exported["rules"] = rules
        exported["output"] = output

    monkeypatch.setattr(fw, "export_results", fake_export)
    matched, objs, grps = fw.filter_collected_rules(policy_hash, str(terms))

    assert len(matched) == 1
    assert exported["rules"][0]["srcCidr"] == "10.0.0.0/24"
