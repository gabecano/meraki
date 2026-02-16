import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import backup_cfg


def test_parse_serial_urls_filters_devices(monkeypatch):
    net_id = "n1"
    url_suffix = f"/networks/{net_id}/devices"
    monkeypatch.setattr(backup_cfg, "net_dict", {net_id: {"type": ["appliance"]}})
    monkeypatch.setattr(
        backup_cfg,
        "dev_url",
        backup_cfg.BASE_URL + f"/networks/{net_id}/devices",
        raising=False,
    )

    api_calls = []

    def fake_get_api(url, payload=None):
        if url == backup_cfg.dev_url:
            return [
                {
                    "serial": "Q2XX-AAAA-AAAA",
                    "name": "MX Appliance",
                    "productType": "appliance",
                },
                {
                    "serial": "Q2XX-BBBB-BBBB",
                    "name": "MS Switch",
                    "productType": "switch",
                },
            ]
        api_calls.append(url)
        return {}

    monkeypatch.setattr(backup_cfg.ac, "get_api", fake_get_api)

    url_list = [backup_cfg.BASE_URL + "/devices/serial/appliance/status"]
    backup_cfg.parse_serial_urls(url_list, net_id, {"appliance"})

    assert backup_cfg.net_dict[net_id][url_suffix] == [
        {
            "serial": "Q2XX-AAAA-AAAA",
            "name": "MX Appliance",
            "productType": "appliance",
        }
    ]
    assert api_calls == [
        backup_cfg.BASE_URL + "/devices/Q2XX-AAAA-AAAA/appliance/status"
    ]


def test_build_urls():
    table = [
        ["networks", "networkId", "devices"],
        ["organizations", "orgId", "policyObjects"],
    ]
    urls = backup_cfg.build_urls(table)
    expected = [
        backup_cfg.BASE_URL + "/networks/networkId/devices",
        backup_cfg.BASE_URL + "/organizations/orgId/policyObjects",
    ]
    assert urls == expected


def test_parse_serial_urls_filters_devices_with_inferred_product_type(monkeypatch):
    net_id = "n1"
    url_suffix = f"/networks/{net_id}/devices"
    monkeypatch.setattr(
        backup_cfg,
        "net_dict",
        {net_id: {"type": ["appliance", "switch", "wireless"]}},
    )
    monkeypatch.setattr(
        backup_cfg,
        "dev_url",
        backup_cfg.BASE_URL + f"/networks/{net_id}/devices",
        raising=False,
    )

    api_calls = []

    def fake_get_api(url, payload=None):
        if url == backup_cfg.dev_url:
            return [
                {
                    "serial": "Q2XX-AAAA-AAAA",
                    "name": "MS Switch",
                    "model": "MS130-8X",
                },
                {
                    "serial": "Q2XX-BBBB-BBBB",
                    "name": "MR AP",
                    "model": "MR46",
                },
            ]
        api_calls.append(url)
        return {}

    monkeypatch.setattr(backup_cfg.ac, "get_api", fake_get_api)

    url_list = [backup_cfg.BASE_URL + "/devices/serial/switch/ports"]
    backup_cfg.parse_serial_urls(url_list, net_id, {"switch"})

    assert backup_cfg.net_dict[net_id][url_suffix] == [
        {
            "serial": "Q2XX-AAAA-AAAA",
            "name": "MS Switch",
            "model": "MS130-8X",
        }
    ]
    assert api_calls == [backup_cfg.BASE_URL + "/devices/Q2XX-AAAA-AAAA/switch/ports"]
