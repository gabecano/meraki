"""Utilities for filtering Meraki firewall rules using search terms.

This module provides helpers for parsing term files, matching firewall rules
against those terms and exporting the scoped rule set. It purposely avoids any
direct API calls so that it can be unit tested with simple in-memory
structures.
"""

from __future__ import annotations

import csv
import json
import re
from ipaddress import IPv4Address, IPv4Network, IPv6Network, ip_address, ip_network
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

Network = Union[IPv4Network, IPv6Network]


def load_terms_file(
    path: Union[str, Path], max_lines: int = 1000
) -> Tuple[List[Network], List[str]]:
    """Load search terms from *path*.

    Returns a tuple ``(ip_terms, str_terms)`` where ``ip_terms`` is a list of
    :class:`ipaddress.IPv4Network`/:class:`ipaddress.IPv6Network` objects and
    ``str_terms`` is a list of lowercase strings for substring matching.

    Empty lines and lines beginning with ``#`` are ignored.  IPv4/IPv6 addresses
    without a prefix length are treated as ``/32`` or ``/128`` respectively.  If
    more than ``max_lines`` entries are present or an invalid term is
    encountered, :class:`ValueError` is raised with the offending line number.
    """

    ip_terms: List[Network] = []
    str_terms: List[str] = []

    with open(path, "r", encoding="utf-8") as handle:
        for idx, raw in enumerate(handle, 1):
            if idx > max_lines:
                raise ValueError(f"terms file exceeds {max_lines} lines")
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            try:
                if "/" in line or _looks_like_ip(line):
                    if "/" in line:
                        net = ip_network(line, strict=False)
                    else:
                        addr = ip_address(line)
                        if isinstance(addr, IPv4Address):
                            net = ip_network(f"{line}/32")
                        else:
                            net = ip_network(f"{line}/128")
                    ip_terms.append(net)
                else:
                    str_terms.append(line.lower())
            except ValueError as exc:
                raise ValueError(f"invalid term '{line}' on line {idx}") from exc
    return ip_terms, str_terms


def _looks_like_ip(value: str) -> bool:
    """Return ``True`` if *value* resembles an IP address or range."""

    return bool(re.fullmatch(r"[0-9a-fA-F.:\-]+", value))


def _parse_ip_range(value: str) -> Optional[Tuple[int, int, int]]:
    """Return ``(version, start, end)`` for an IP range ``start-end``.

    ``version`` is ``4`` or ``6``.  ``start`` and ``end`` are integers suitable
    for comparison.  Returns ``None`` if *value* is not a range.
    """

    if "-" not in value:
        return None
    try:
        start_str, end_str = value.split("-", 1)
        start = ip_address(start_str)
        end = ip_address(end_str)
        if start.version != end.version:
            raise ValueError
        return start.version, int(start), int(end)
    except ValueError:
        return None


def _extract_network_items(
    rule: Dict[str, object],
    objects: Dict[str, Dict[str, object]],
    groups: Dict[str, Dict[str, object]],
) -> Tuple[
    List[
        Tuple[
            Optional[Network],
            Optional[Tuple[int, int, int]],
            Optional[str],
            Optional[str],
        ]
    ],
    Set[str],
    Dict[str, Set[str]],
]:
    """Extract network or range information from a rule.

    Returns a tuple ``(items, obj_refs, grp_members)`` where ``items`` is a list
    of ``(network, ip_range, object_id, group_id)`` tuples. ``network`` is an
    :class:`ipaddress` network when available, otherwise ``None`` and ``ip_range``
    contains ``(version,start,end)`` for raw ranges. ``obj_refs`` is a set of all
    object IDs referenced directly or via groups. ``grp_members`` maps group IDs
    to the set of object IDs they contain.
    """

    items: List[
        Tuple[
            Optional[Network],
            Optional[Tuple[int, int, int]],
            Optional[str],
            Optional[str],
        ]
    ] = []
    obj_refs: Set[str] = set()
    grp_members: Dict[str, Set[str]] = {}

    fields = []
    for key in ("srcCidr", "srcCidrs", "destCidr", "destCidrs"):
        value = rule.get(key)
        if value is None:
            continue
        if isinstance(value, list):
            fields.extend(str(v) for v in value)
        else:
            fields.extend(str(v) for v in str(value).split(","))

    for raw in fields:
        raw = raw.strip()
        if not raw:
            continue
        if raw.startswith("OBJ("):
            obj_id = raw
            obj = objects.get(obj_id)
            if obj and obj.get("cidr"):
                try:
                    net = ip_network(str(obj["cidr"]), strict=False)
                    items.append((net, None, obj_id, None))
                except ValueError:
                    pass
            obj_refs.add(obj_id)
        elif raw.startswith("GRP("):
            grp_id = raw
            grp = groups.get(grp_id, {})
            obj_ids = grp.get("objectIds", [])
            grp_members.setdefault(grp_id, set()).update(obj_ids)
            for obj_id in obj_ids:
                obj_refs.add(obj_id)
                obj = objects.get(obj_id)
                if obj and obj.get("cidr"):
                    try:
                        net = ip_network(str(obj["cidr"]), strict=False)
                        items.append((net, None, obj_id, grp_id))
                    except ValueError:
                        pass
        else:
            # plain IP/CIDR or range
            range_info = _parse_ip_range(raw)
            if range_info:
                items.append((None, range_info, None, None))
            else:
                try:
                    net = ip_network(raw, strict=False)
                except ValueError:
                    try:
                        addr = ip_address(raw)
                        if isinstance(addr, IPv4Address):
                            net = ip_network(f"{raw}/32")
                        else:
                            net = ip_network(f"{raw}/128")
                    except ValueError:
                        continue
                items.append((net, None, None, None))
    return items, obj_refs, grp_members


def _range_overlaps(range_info: Tuple[int, int, int], network: Network) -> bool:
    version, start, end = range_info
    if version != network.version:
        return False
    net_start = int(network.network_address)
    net_end = int(network.broadcast_address)
    return not (end < net_start or start > net_end)


def filter_ruleset(
    rules: Sequence[Dict[str, object]],
    objects: Dict[str, Dict[str, object]],
    groups: Dict[str, Dict[str, object]],
    ip_terms: Iterable[Network],
    str_terms: Iterable[str],
    networks: Optional[Iterable[str]] = None,
    rule_types: Optional[Iterable[str]] = None,
) -> Tuple[
    List[Dict[str, object]], Dict[str, Dict[str, object]], Dict[str, Dict[str, object]]
]:
    """Filter *rules* based on search *terms*.

    Returns ``(matched_rules, scoped_objects, scoped_groups)``. ``networks`` and
    ``rule_types`` limit the candidate rules before term matching. Only policy
    objects and groups referenced by matched rules are included in the result.
    Group membership is pruned to the set of member object IDs that contributed
    to a match.
    """

    network_set = set(networks or [])
    type_set = set(rule_types or [])

    matched_rules: List[Dict[str, object]] = []
    used_objects: Set[str] = set()
    used_groups: Dict[str, Set[str]] = {}

    for rule in rules:
        if network_set:
            rule_net = str(rule.get("networkId") or rule.get("network"))
            if rule_net not in network_set:
                continue
        if type_set:
            rule_type = str(rule.get("rule_type") or rule.get("type"))
            if rule_type not in type_set:
                continue

        items, obj_refs_all, grp_members_all = _extract_network_items(
            rule, objects, groups
        )
        matched = False
        matched_obj_ids: Set[str] = set()
        matched_grp_members: Dict[str, Set[str]] = {}

        for term in ip_terms:
            for net, rng, obj_id, grp_id in items:
                overlap = False
                if net and term.overlaps(net):
                    overlap = True
                elif rng and _range_overlaps(rng, term):
                    overlap = True
                if overlap:
                    matched = True
                    if obj_id:
                        matched_obj_ids.add(obj_id)
                    if grp_id:
                        matched_grp_members.setdefault(grp_id, set()).add(obj_id)
            if matched:
                break

        if not matched:
            # Build list of string fields from rule
            str_fields: List[str] = []
            for val in rule.values():
                if isinstance(val, str):
                    str_fields.append(val.lower())
                elif isinstance(val, list):
                    str_fields.extend(str(v).lower() for v in val)
            for term in str_terms:
                if any(term in field for field in str_fields):
                    matched = True
                    break
                if not matched:
                    for obj_id in obj_refs_all:
                        obj = objects.get(obj_id)
                        if obj and term in str(obj.get("name", "")).lower():
                            matched = True
                            matched_obj_ids.add(obj_id)
                            break
                if matched:
                    break
                for grp_id in grp_members_all:
                    grp = groups.get(grp_id)
                    if grp and term in str(grp.get("name", "")).lower():
                        matched = True
                        matched_grp_members[grp_id] = set(grp_members_all[grp_id])
                        matched_obj_ids.update(grp_members_all[grp_id])
                        break
                if matched:
                    break

        if not matched:
            continue

        matched_rules.append(rule)

        if not matched_obj_ids:
            matched_obj_ids.update(obj_refs_all)
            for grp_id, members in grp_members_all.items():
                matched_grp_members.setdefault(grp_id, set(members))
        else:
            for grp_id, members in grp_members_all.items():
                if grp_id not in matched_grp_members:
                    matched_grp_members[grp_id] = set(members)

        for obj_id in matched_obj_ids:
            used_objects.add(obj_id)
        for grp_id, members in matched_grp_members.items():
            used_groups.setdefault(grp_id, set()).update(members)

    scoped_objects = {
        obj_id: objects[obj_id] for obj_id in used_objects if obj_id in objects
    }
    scoped_groups: Dict[str, Dict[str, object]] = {}
    for grp_id, members in used_groups.items():
        grp = groups.get(grp_id)
        if not grp:
            continue
        grp_copy = grp.copy()
        grp_copy["objectIds"] = [
            obj for obj in grp.get("objectIds", []) if obj in members
        ]
        scoped_groups[grp_id] = grp_copy
        for obj in grp_copy["objectIds"]:
            if obj in objects:
                scoped_objects.setdefault(obj, objects[obj])

    return matched_rules, scoped_objects, scoped_groups


def export_results(
    rules: Sequence[Dict[str, object]],
    objects: Dict[str, Dict[str, object]],
    groups: Dict[str, Dict[str, object]],
    output: Optional[Union[str, Path]] = None,
) -> None:
    """Export *rules*, *objects* and *groups* to ``output``.

    If *output* is ``None``, JSON is written to stdout.  Otherwise the extension
    determines the format: ``.json`` for JSON and ``.csv`` for CSV (rules only).
    """

    if output is None:
        print(
            json.dumps(
                {"rules": list(rules), "objects": objects, "groups": groups}, indent=2
            )
        )
        return

    path = Path(output)
    if path.suffix.lower() == ".csv":
        if rules:
            keys = sorted(set().union(*(r.keys() for r in rules)))
        else:
            keys = []
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=keys)
            writer.writeheader()
            for rule in rules:
                writer.writerow({k: rule.get(k, "") for k in keys})
    else:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(
                {"rules": list(rules), "objects": objects, "groups": groups},
                handle,
                indent=2,
            )
