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
        exported["called"] = True

    monkeypatch.setattr(fw, "export_results", fake_export)
    matched, objs, grps = fw.filter_collected_rules(policy_hash, str(terms))

    assert len(matched) == 1
    assert "called" not in exported


def test_output_xlsx_uses_custom_name(monkeypatch, tmp_path):
    terms = tmp_path / "terms.txt"
    terms.write_text("")
    out_file = tmp_path / "custom.xlsx"

    monkeypatch.setattr(fw, "get_ruleset_folder", lambda org: str(tmp_path / "default"))

    def fake_get_api(url):
        if "vpnFirewallRules" in url:
            return {"rules": []}
        return []

    monkeypatch.setattr(fw.ac, "get_api", fake_get_api)
    monkeypatch.setattr(fw.ac, "select_org", lambda orgs: ("Org", "1"))
    monkeypatch.setattr(fw.ac, "get_org_nets", lambda org_info: [])
    monkeypatch.setattr(fw.ac, "build_net_dict", lambda nets: {})
    monkeypatch.setattr(
        fw.ac, "build_obj_hash", lambda org_info: {"objects": {}, "groups": {}}
    )

    captured = {}

    def fake_filter(
        policy_hash, terms_file, networks=None, rule_types=None, output=None
    ):
        captured["output"] = output
        return [], {}, {}

    monkeypatch.setattr(fw, "filter_collected_rules", fake_filter)

    prefixes = []

    def fake_write_row(row, sheet, prefix, index):
        prefixes.append(prefix)

    monkeypatch.setattr(fw.excelhelper, "write_row", fake_write_row)

    fw.main(["--terms", str(terms), "--output", str(out_file)])

    assert captured["output"] is None
    assert prefixes
    assert prefixes[0] == str(out_file.with_suffix(""))


def test_prints_full_path_for_custom_xlsx(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    terms = tmp_path / "terms.txt"
    terms.write_text("")
    out_file = tmp_path / "custom.xlsx"

    monkeypatch.setattr(fw, "get_ruleset_folder", lambda org: str(tmp_path / "default"))

    def fake_get_api(url):
        if "vpnFirewallRules" in url:
            return {"rules": []}
        return []

    monkeypatch.setattr(fw.ac, "get_api", fake_get_api)
    monkeypatch.setattr(fw.ac, "select_org", lambda orgs: ("Org", "1"))
    monkeypatch.setattr(fw.ac, "get_org_nets", lambda org_info: [])
    monkeypatch.setattr(fw.ac, "build_net_dict", lambda nets: {})
    monkeypatch.setattr(
        fw.ac, "build_obj_hash", lambda org_info: {"objects": {}, "groups": {}}
    )

    monkeypatch.setattr(
        fw, "filter_collected_rules", lambda *args, **kwargs: ([], {}, {})
    )
    monkeypatch.setattr(fw.excelhelper, "write_row", lambda *args, **kwargs: None)

    fw.main(["--terms", str(terms), "--output", out_file.name])
    captured = capsys.readouterr()
    assert str(out_file) in captured.out
