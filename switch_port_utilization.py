import argparse
from datetime import datetime
from typing import Dict, Iterable, List, Optional, Tuple

from tools import api_v2_common as ac

OS_API_KEY = ac.OS_API_KEY
BASE_URL = ac.BASE_URL
MAX_TIMESPAN_DAYS = 31
DEFAULT_TIMESPAN_DAYS = 30
DEFAULT_USAGE_THRESHOLD_KB = 1024
DEFAULT_STATUS_FILTERS = ("disconnected", "disabled")
STATUS_CHANGE_EVENT_TYPES = ("port_status_change",)


def fetch_org_info() -> Tuple[str, str]:
    org_data = ac.get_api(ac.ORG_URL)
    return ac.select_org(org_data)


def fetch_networks(org_info: Tuple[str, str]) -> List[Dict[str, str]]:
    return ac.get_org_nets(org_info)


def list_networks(net_list: Iterable[Dict[str, str]]) -> None:
    print("Available networks:")
    for net in net_list:
        print(f"- {net['name']} ({net['id']})")


def resolve_network(
    net_list: Iterable[Dict[str, str]],
    network_id: Optional[str],
    network_name: Optional[str],
) -> Dict[str, str]:
    if network_id:
        for net in net_list:
            if net["id"] == network_id:
                return net
        raise ValueError(f"Network ID '{network_id}' not found.")

    if network_name:
        matches = [
            net
            for net in net_list
            if net["name"].strip().lower() == network_name.strip().lower()
        ]
        if not matches:
            raise ValueError(f"Network name '{network_name}' not found.")
        if len(matches) > 1:
            raise ValueError(
                "Multiple networks matched the name. Use --network-id instead."
            )
        return matches[0]

    raise ValueError("Provide --network or --network-id to select a network.")


def fetch_network_devices(network_id: str) -> List[Dict[str, str]]:
    url = f"{BASE_URL}/networks/{network_id}/devices"
    return ac.get_api(url)


def filter_switches(devices: Iterable[Dict[str, str]]) -> List[Dict[str, str]]:
    switches = []
    for device in devices:
        model = device.get("model", "")
        if model.startswith("MS"):
            switches.append(device)
    return switches


def list_devices(devices: Iterable[Dict[str, str]]) -> None:
    print("Available switch devices:")
    for dev in devices:
        name = dev.get("name") or dev.get("serial")
        print(f"- {name} ({dev['serial']}) [{dev.get('model', 'unknown')}]")


def resolve_devices(
    devices: Iterable[Dict[str, str]],
    device_name: Optional[str],
    all_devices: bool,
) -> List[Dict[str, str]]:
    if all_devices:
        return list(devices)

    if device_name:
        matches = []
        for dev in devices:
            name = dev.get("name") or ""
            if name.strip().lower() == device_name.strip().lower():
                matches.append(dev)
            elif dev.get("serial") == device_name:
                matches.append(dev)
        if not matches:
            raise ValueError(f"Device '{device_name}' not found in network.")
        return matches

    raise ValueError("Provide --device or --all-devices to select a switch.")


def fetch_ports(serial: str) -> List[Dict[str, str]]:
    url = f"{BASE_URL}/devices/{serial}/switch/ports"
    return ac.get_api(url)


def fetch_port_statuses(serial: str, timespan_seconds: int) -> List[Dict[str, str]]:
    url = (
        f"{BASE_URL}/devices/{serial}/switch/ports/statuses"
        f"?timespan={timespan_seconds}"
    )
    return ac.get_api(url)


def fetch_port_status_events(
    network_id: str, serial: str, timespan_seconds: int
) -> Dict[str, Dict[str, Optional[str]]]:
    url = (
        f"{BASE_URL}/networks/{network_id}/events?"
        "productType=switch&"
        f"deviceSerial={serial}&"
        f"timespan={timespan_seconds}&"
        "perPage=1000&"
        + "".join(
            f"includedEventTypes[]={event_type}&"
            for event_type in STATUS_CHANGE_EVENT_TYPES
        )
    )
    port_changes: Dict[str, Dict[str, Optional[str]]] = {}
    while url:
        data = ac.get_api(url)
        if not isinstance(data, dict):
            break
        for event in data.get("events", []):
            port_id = extract_port_id(event)
            if not port_id:
                continue
            event_type = event.get("eventType") or event.get("type") or "unknown"
            occurred_at = event.get("occurredAt")
            status = extract_status_change(event)
            existing = port_changes.get(port_id)
            if not existing:
                port_changes[port_id] = {
                    "event_type": str(event_type),
                    "occurred_at": str(occurred_at) if occurred_at else None,
                    "status": status,
                }
                continue
            if is_newer_event(existing.get("occurred_at"), occurred_at):
                port_changes[port_id] = {
                    "event_type": str(event_type),
                    "occurred_at": str(occurred_at) if occurred_at else None,
                    "status": status,
                }
        url = data.get("nextPageUrl")
    return port_changes


def extract_port_id(event: Dict[str, object]) -> Optional[str]:
    event_data = event.get("eventData", {})
    if isinstance(event_data, dict):
        for key in ("portId", "port", "portNumber", "portNum"):
            if key in event_data:
                return str(event_data[key])
    for key in ("portId", "port", "portNumber", "portNum"):
        if key in event:
            return str(event[key])
    return None


def extract_status_change(event: Dict[str, object]) -> Optional[str]:
    event_data = event.get("eventData", {})
    status_keys = ("newStatus", "status", "portStatus", "linkStatus")
    if isinstance(event_data, dict):
        for key in status_keys:
            if key in event_data:
                return str(event_data[key])
    for key in status_keys:
        if key in event:
            return str(event[key])
    return None


def parse_event_timestamp(timestamp: Optional[str]) -> Optional[datetime]:
    if not timestamp:
        return None
    try:
        return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        return None


def is_newer_event(
    existing_timestamp: Optional[str], candidate_timestamp: Optional[str]
) -> bool:
    existing_dt = parse_event_timestamp(existing_timestamp)
    candidate_dt = parse_event_timestamp(candidate_timestamp)
    if candidate_dt is None:
        return False
    if existing_dt is None:
        return True
    return candidate_dt > existing_dt


def normalize_usage_kb(usage: object) -> float:
    if isinstance(usage, (int, float)):
        return float(usage)
    if isinstance(usage, dict):
        if "total" in usage:
            return float(usage.get("total", 0))
        sent = float(usage.get("sent", 0))
        recv = float(usage.get("recv", 0))
        return sent + recv
    return 0.0


def build_port_lookup(ports: Iterable[Dict[str, str]]) -> Dict[str, Dict[str, str]]:
    lookup = {}
    for port in ports:
        port_id = str(port.get("portId") or port.get("port") or port.get("number"))
        if port_id:
            lookup[port_id] = port
    return lookup


def find_unused_ports(
    ports: Iterable[Dict[str, str]],
    statuses: Iterable[Dict[str, str]],
    port_changes: Dict[str, Dict[str, Optional[str]]],
    usage_threshold_kb: int,
    status_filter: Iterable[str],
) -> List[Dict[str, object]]:
    port_lookup = build_port_lookup(ports)
    status_set = {status.lower() for status in status_filter}
    unused = []

    for status in statuses:
        port_id = str(
            status.get("portId") or status.get("port") or status.get("number")
        )
        usage_kb = normalize_usage_kb(status.get("usageInKb", 0))
        current_status = str(status.get("status", "unknown")).lower()
        if status_set and current_status not in status_set:
            continue
        if usage_kb > usage_threshold_kb:
            continue
        port_info = port_lookup.get(port_id, {})
        change_event = port_changes.get(port_id)
        unused.append(
            {
                "port_id": port_id,
                "usage_kb": usage_kb,
                "status": status.get("status"),
                "enabled": port_info.get("enabled"),
                "status_changed": bool(change_event),
                "last_status_change_at": (
                    change_event.get("occurred_at") if change_event else None
                ),
                "last_status_change_status": (
                    change_event.get("status") if change_event else None
                ),
                "name": port_info.get("name") or port_info.get("tags"),
                "vlan": port_info.get("vlan"),
            }
        )

    return unused


def print_unused_ports(
    device: Dict[str, str], unused_ports: List[Dict[str, object]]
) -> None:
    device_name = device.get("name") or device.get("serial")
    print("\nUnused switch ports")
    print(f"Device: {device_name} ({device.get('serial')})")
    if not unused_ports:
        print("No unused ports matched the criteria.")
        return
    header = (
        f"{'Port':<6} {'Status':<12} {'Enabled':<8} "
        f"{'Changed':<8} {'Last Change':<20} "
        f"{'Usage KB':<10} {'VLAN':<6} Name"
    )
    print(header)
    print("-" * len(header))
    for port in unused_ports:
        last_change = port.get("last_status_change_at") or "-"
        print(
            f"{port['port_id']:<6} {str(port['status']):<12} "
            f"{str(port['enabled']):<8} {str(port['status_changed']):<8} "
            f"{last_change:<20} "
            f"{port['usage_kb']:<10.2f} "
            f"{str(port['vlan']):<6} {port['name']}"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Identify switch ports with minimal traffic over a period of time."
        )
    )
    parser.add_argument("--network", help="Friendly network name.")
    parser.add_argument("--network-id", help="Meraki network ID.")
    parser.add_argument("--list-networks", action="store_true", help="List networks.")
    parser.add_argument(
        "--list-devices", action="store_true", help="List switch devices."
    )
    parser.add_argument("--device", help="Switch device name or serial.")
    parser.add_argument(
        "--all-devices",
        action="store_true",
        help="Scan all switch devices in the network.",
    )
    parser.add_argument(
        "--timespan-days",
        type=int,
        default=None,
        help=(
            "Number of days to look back for port utilization (default: 30). "
            "Values above 31 are capped to the Meraki API timespan limit."
        ),
    )
    parser.add_argument(
        "--usage-threshold-kb",
        type=int,
        default=None,
        help="Maximum usage in KB to consider a port unused (default: 1024).",
    )
    parser.add_argument(
        "--status-filter",
        action="append",
        help=(
            "Port status values to include (repeatable). "
            "Defaults to disconnected and disabled."
        ),
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    org_info = fetch_org_info()
    networks = fetch_networks(org_info)

    if args.list_networks:
        list_networks(networks)
        return

    try:
        network = resolve_network(networks, args.network_id, args.network)
    except ValueError as exc:
        print(exc)
        list_networks(networks)
        return

    devices = filter_switches(fetch_network_devices(network["id"]))
    if args.list_devices:
        list_devices(devices)
        return

    if not devices:
        print("No switch devices found in the selected network.")
        return

    try:
        selected_devices = resolve_devices(devices, args.device, args.all_devices)
    except ValueError as exc:
        print(exc)
        list_devices(devices)
        return

    if args.timespan_days is None:
        timespan_days = DEFAULT_TIMESPAN_DAYS
        print(f"Using default timespan days: {DEFAULT_TIMESPAN_DAYS}")
    else:
        timespan_days = args.timespan_days
    timespan_days = max(timespan_days, 1)
    if timespan_days > MAX_TIMESPAN_DAYS:
        print(
            f"Requested timespan of {timespan_days} days exceeds the Meraki API "
            f"limit. Capping to {MAX_TIMESPAN_DAYS} days."
        )
    timespan_days = min(timespan_days, MAX_TIMESPAN_DAYS)
    timespan_seconds = timespan_days * 24 * 60 * 60
    if args.usage_threshold_kb is None:
        usage_threshold_kb = DEFAULT_USAGE_THRESHOLD_KB
        print(f"Using default usage threshold KB: {DEFAULT_USAGE_THRESHOLD_KB}")
    else:
        usage_threshold_kb = args.usage_threshold_kb

    if args.status_filter:
        status_filter = args.status_filter
    else:
        status_filter = list(DEFAULT_STATUS_FILTERS)
        print("Using default status filters: " f"{', '.join(DEFAULT_STATUS_FILTERS)}")

    for device in selected_devices:
        serial = device["serial"]
        ports = fetch_ports(serial)
        statuses = fetch_port_statuses(serial, timespan_seconds)
        port_changes = fetch_port_status_events(network["id"], serial, timespan_seconds)
        unused_ports = find_unused_ports(
            ports, statuses, port_changes, usage_threshold_kb, status_filter
        )
        print_unused_ports(device, unused_ports)


if __name__ == "__main__":
    main()
