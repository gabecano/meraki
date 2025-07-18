import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import backup_cfg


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

