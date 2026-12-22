"""Roles: the job somebody has here, and the tools that come with it. The table itself is policies/data.json."""
import json
from collections.abc import Iterable
from pathlib import Path


class Roles:
    def __init__(self, folder: Path) -> None:
        table = json.loads((folder / "data.json").read_text(encoding="utf-8"))
        self.groups = {name: frozenset(roles) for name, roles in table["groups"].items()}
        self.tools: dict[str, str] = table["tools"]  # a tool, and the group that may use it

    def known(self, names: Iterable[str]) -> tuple[str, ...]:
        """Only the roles that mean something here. Keycloak has a few of its own, and they open nothing."""
        return tuple(sorted(self.groups["everyone"].intersection(names)))

    def may_use(self, roles: Iterable[str], tool: str) -> bool:
        """A tool that isn't in the table is for nobody."""
        group = self.groups.get(self.tools.get(tool, ""), frozenset())
        return not group.isdisjoint(roles)
