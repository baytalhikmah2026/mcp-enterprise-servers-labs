"""Which country a caller's address belongs to. A hint, never a proof: it can add a no, and it never earns a yes."""
import csv
from ipaddress import ip_address, ip_network
from pathlib import Path
from typing import NamedTuple


class Region(NamedTuple):
    country: str
    region: str  # eu, us, other, unknown; or inside, when the caller never came through the front door


UNKNOWN, INSIDE = Region("", "unknown"), Region("", "inside")


class AddressBook:
    def __init__(self, path: Path) -> None:
        with path.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(line for line in file if not line.startswith("#")))
        ranges = [(ip_network(row["range"]), Region(row["country"], row["region"])) for row in rows]
        # The smallest range first: a single house says more than the whole street
        self.ranges = sorted(ranges, key=lambda entry: entry[0].prefixlen, reverse=True)

    def look_up(self, address: str) -> Region:
        try:
            wanted = ip_address(address)
        except ValueError:
            return UNKNOWN
        return next((where for area, where in self.ranges if wanted.version == area.version and wanted in area), UNKNOWN)
