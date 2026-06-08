from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from awsomecli.state import StateManager


class AliasStore:
    def __init__(self, state: StateManager):
        self._state = state

    def resolve(self, resource_id: str) -> str | None:
        return self._state.all_aliases().get(resource_id)

    def find_by_suffix(self, name: str) -> str | None:
        """Find an alias whose key equals name or ends with /name (ARN suffix match)."""
        for key, alias in self._state.all_aliases().items():
            if key == name or key.endswith("/" + name):
                return alias
        return None

    def display(self, resource_id: str) -> str:
        """Return alias if known, otherwise a shortened version of the ID."""
        alias = self.resolve(resource_id)
        if alias:
            return alias
        if resource_id.startswith("arn:"):
            # arn:aws:ecs:region:account:cluster/name → name
            return resource_id.split("/")[-1] if "/" in resource_id else resource_id.split(":")[-1]
        if resource_id.startswith("https://"):
            return resource_id.rstrip("/").split("/")[-1]
        return resource_id

    def register(self, resource_id: str, alias: str):
        self._state.set(f"aliases.{resource_id}", alias)

    def remove_by_alias(self, alias: str):
        aliases = dict(self._state.all_aliases())
        to_delete = [rid for rid, a in aliases.items() if a == alias]
        for rid in to_delete:
            del aliases[rid]
        self._state._data["aliases"] = aliases
        self._state._save()

    def list_all(self) -> list[tuple[str, str]]:
        """Returns list of (alias, resource_id) pairs sorted by alias."""
        return sorted(
            (alias, rid) for rid, alias in self._state.all_aliases().items()
        )
