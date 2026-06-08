import json
from pathlib import Path
from typing import Any

_DEFAULT_STATE: dict = {
    "aws_profile": "default",
    "aws_region": "us-east-1",
    "context": {
        "ecs": {"cluster_arn": None, "cluster_name": None, "service_arn": None, "service_name": None, "task_arn": None},
        "s3": {"bucket": None, "prefix": ""},
        "lambda": {"function_name": None, "qualifier": None},
        "sqs": {"queue_url": None},
        "cloudwatch": {"log_group": None, "log_stream": None, "alarm_name": None},
    },
    "aliases": {},
}

STATE_PATH = Path.home() / ".awsomecli" / "state.json"

# Fields to clear when going "back" from a given entity level.
# Each entry clears that level and everything below it.
_CLEAR_LEVELS: dict[str, dict[str, list[str]]] = {
    "ecs": {
        "cluster": ["cluster_arn", "cluster_name", "service_arn", "service_name", "task_arn"],
        "service": ["service_arn", "service_name", "task_arn"],
        "task":    ["task_arn"],
    },
    "s3": {
        "bucket": ["bucket", "prefix"],
        "prefix": ["prefix"],
    },
    "lambda": {
        "function": ["function_name", "qualifier"],
    },
    "sqs": {
        "queue": ["queue_url"],
    },
    "cloudwatch": {
        "log-group":  ["log_group", "log_stream"],
        "log-stream": ["log_stream"],
        "alarm":      ["alarm_name"],
    },
}


def _deep_merge(base: dict, override: dict) -> dict:
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


class StateManager:
    def __init__(self, path: Path | None = None):
        self.path = path or STATE_PATH
        self._data = self._load()

    def _load(self) -> dict:
        if self.path.exists():
            with open(self.path) as f:
                saved = json.load(f)
            return _deep_merge(_DEFAULT_STATE, saved)
        import copy
        return copy.deepcopy(_DEFAULT_STATE)

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "w") as f:
            json.dump(self._data, f, indent=2)

    def get(self, path: str, default: Any = None) -> Any:
        parts = path.split(".")
        node = self._data
        for part in parts:
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node

    def set(self, path: str, value: Any):
        parts = path.split(".")
        node = self._data
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = value
        self._save()

    def clear_context(self, service: str | None = None, entity: str | None = None):
        import copy
        if service is None:
            self._data["context"] = copy.deepcopy(_DEFAULT_STATE["context"])
        elif entity is not None:
            fields = _CLEAR_LEVELS.get(service, {}).get(entity)
            if fields is None:
                raise ValueError(
                    f"Unknown entity '{entity}' for service '{service}'. "
                    f"Valid: {list(_CLEAR_LEVELS.get(service, {}).keys())}"
                )
            svc_ctx = self._data["context"].setdefault(service, {})
            defaults = _DEFAULT_STATE["context"].get(service, {})
            for field in fields:
                svc_ctx[field] = defaults.get(field)
        elif service in self._data.get("context", {}):
            self._data["context"][service] = copy.deepcopy(
                _DEFAULT_STATE["context"].get(service, {})
            )
        self._save()

    @property
    def profile(self) -> str:
        return self._data.get("aws_profile", "default")

    @profile.setter
    def profile(self, value: str):
        self._data["aws_profile"] = value
        self._save()

    @property
    def region(self) -> str:
        return self._data.get("aws_region", "us-east-1")

    @region.setter
    def region(self, value: str):
        self._data["aws_region"] = value
        self._save()

    def all_context(self) -> dict:
        return self._data.get("context", {})

    def all_aliases(self) -> dict:
        return self._data.get("aliases", {})
