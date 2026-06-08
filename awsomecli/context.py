from __future__ import annotations
from dataclasses import dataclass, field

from awsomecli.state import StateManager
from awsomecli.aliases import AliasStore

_current: AppContext | None = None


@dataclass
class AppContext:
    state: StateManager
    aliases: AliasStore
    _clients: dict = field(default_factory=dict, repr=False)
    active_service: str | None = field(default=None, repr=False)  # current working service

    def client(self, service: str):
        key = (service, self.state.profile, self.state.region)
        if key not in self._clients:
            import boto3
            # Only pass profile_name when explicitly set — passing "default" forces
            # boto3 to look for a named profile and skips env-var credentials
            # (e.g. those injected by tools like `assume` or `aws-vault`).
            profile = self.state.profile
            session = boto3.Session(
                profile_name=profile if profile and profile != "default" else None,
                region_name=self.state.region or None,
            )
            self._clients[key] = session.client(service)
        return self._clients[key]

    def invalidate_clients(self):
        """Call after changing profile or region."""
        self._clients.clear()

    @classmethod
    def create(cls) -> AppContext:
        state = StateManager()
        return cls(state=state, aliases=AliasStore(state))


def get_ctx() -> AppContext:
    global _current
    if _current is None:
        _current = AppContext.create()
    return _current


def set_ctx(ctx: AppContext):
    global _current
    _current = ctx
