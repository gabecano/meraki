import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import event_collector as ec


def test_find_dev_user_found():
    db = {"alice": ["laptop", "tablet"], "bob": ["phone"]}
    assert ec.find_dev_user(db, "tablet") == "alice"


def test_find_dev_user_none():
    db = {"alice": ["laptop"], "bob": ["phone"]}
    assert ec.find_dev_user(db, "router") is None

