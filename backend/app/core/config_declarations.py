import json
import math
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass

PLACEHOLDER = re.compile(r"^\$\{([A-Z][A-Z0-9_]*)(?::(.*))?\}$")
PATH_KEY = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
PREFIX = "CFG__"
EXAMPLE_HEADER = "# Generated from config/application.yaml; local defaults only.\n"


class ConfigurationError(ValueError):
    """Configuration is invalid; never include configuration values."""


def reject_constant(value: str) -> None:
    raise ValueError("non-finite number")


def parse_json(raw: str) -> object:
    result = json.loads(raw, parse_constant=reject_constant)
    if isinstance(result, float) and not math.isfinite(result):
        raise ValueError("non-finite number")
    return result


@dataclass(frozen=True)
class Declaration:
    name: str
    default: object
    default_text: str | None


def declaration(value: object) -> Declaration | None:
    if not isinstance(value, str) or "$" not in value:
        return None
    if "${" not in value:
        return None
    match = PLACEHOLDER.fullmatch(value)
    if not match:
        raise ConfigurationError("invalid configuration placeholder")
    name, raw = match.groups()
    if name.startswith(PREFIX) or name == "CONFIG_FILE":
        raise ConfigurationError("reserved configuration variable name")
    if raw is None:
        return Declaration(name, None, None)
    try:
        default = parse_json(raw)
    except ValueError:
        raise ConfigurationError("invalid configuration placeholder default") from None
    if isinstance(default, (dict, list)):
        raise ConfigurationError("placeholder default must be a JSON scalar")
    if isinstance(default, str) and (not default.strip() or "\n" in default or "\r" in default or "${" in default):
        raise ConfigurationError("placeholder string default must be nonempty and single-line")
    return Declaration(name, default, raw)


def assert_fixed_array(value: list[object]) -> None:
    for item in value:
        if isinstance(item, (dict, list)):
            raise ConfigurationError("configuration arrays must contain scalar values")
        if declaration(item) is not None:
            raise ConfigurationError("array elements cannot declare environment variables")


def leaves(data: dict[str, object], path: tuple[str, ...] = ()) -> Iterator[tuple[dict[str, object], str, tuple[str, ...], object]]:
    for key, value in data.items():
        if not isinstance(key, str) or not PATH_KEY.fullmatch(key):
            raise ConfigurationError("invalid configuration key")
        current = (*path, key)
        if isinstance(value, dict):
            yield from leaves(value, current)
        else:
            if isinstance(value, list):
                assert_fixed_array(value)
            yield data, key, current, value


def describe(data: dict[str, object]) -> dict[str, Declaration]:
    result: dict[str, Declaration] = {}
    for _, _, _, value in leaves(data):
        item = declaration(value)
        if item is None:
            continue
        if item.name in result:
            raise ConfigurationError(f"duplicate configuration variable: {item.name}")
        result[item.name] = item
    return result


def temporary_name(path: tuple[str, ...]) -> str:
    return PREFIX + "__".join(part.upper() for part in path)


def convert(raw: str, default: object, required: bool) -> object:
    if not raw.strip():
        raise ConfigurationError("empty configuration value")
    if required or isinstance(default, str):
        return raw
    if default is None:
        if raw == "null":
            return None
        return raw
    return parse_json(raw)


def check_environment_keys(data: dict[str, object], local: Mapping[str, str], system: Mapping[str, str]) -> None:
    named = describe(data)
    paths = {temporary_name(path) for _, _, path, _ in leaves(data)}
    for key in local:
        if key not in named and key not in paths and key != "CONFIG_FILE":
            raise ConfigurationError(f"unknown local configuration variable: {key}")
    for key in system:
        if key.startswith(PREFIX) and key not in paths:
            raise ConfigurationError(f"unknown temporary configuration path: {key}")


def database_environment(system: Mapping[str, str]) -> Mapping[str, str]:
    if "DATABASE_URL" in system or "CFG__DATABASE__URL" in system:
        return system
    keys = [key for key in system if re.fullmatch(r"POSTGRES_[1-9][0-9]*(?:_[A-Z][A-Z0-9]*)?_URL", key)]
    if len(keys) > 1:
        raise ConfigurationError("multiple PostgreSQL connections; explicitly select DATABASE_URL")
    if keys:
        return {**system, "DATABASE_URL": system[keys[0]]}
    return system


def resolved_value(original: object, path: tuple[str, ...], local: Mapping[str, str], system: Mapping[str, str]) -> object:
    item = declaration(original)
    default = original
    required = False
    if item is not None:
        default = item.default
        required = item.default_text is None
    raw = None
    alias = temporary_name(path)
    if item is not None and item.name == "DATABASE_URL" and path == ("database", "url"):
        system = database_environment(system)
    for source in (local, system):
        if item is not None and item.name in source:
            raw = source[item.name]
        if alias in source:
            raw = source[alias]
    if raw is None:
        if required and item is not None:
            raise ConfigurationError(f"missing configuration variable: {item.name}")
        return default
    try:
        return convert(raw, default, required)
    except ValueError:
        raise ConfigurationError("invalid configuration field: " + ".".join(path)) from None


def resolve(data: dict[str, object], local: Mapping[str, str], system: Mapping[str, str]) -> None:
    check_environment_keys(data, local, system)
    for parent, key, path, original in leaves(data):
        parent[key] = resolved_value(original, path, local, system)


def example_value(item: Declaration) -> str:
    if item.default_text is None:
        return ""
    if isinstance(item.default, str):
        if re.fullmatch(r"[A-Za-z0-9_.:/@%+,\-]+", item.default):
            return item.default
        return json.dumps(item.default, ensure_ascii=False)
    return item.default_text


def render_example(data: dict[str, object]) -> str:
    result = EXAMPLE_HEADER
    for item in describe(data).values():
        result += f"{item.name}={example_value(item)}\n"
    return result


def validation_environment(data: dict[str, object], supplied: object) -> dict[str, str]:
    required = {name for name, item in describe(data).items() if item.default_text is None}
    if not isinstance(supplied, dict) or supplied.keys() != required:
        raise ConfigurationError("configuration validation fixture must match required variables: " + ", ".join(sorted(required)))
    result: dict[str, str] = {}
    for name, value in supplied.items():
        if not isinstance(value, str) or not value.strip():
            raise ConfigurationError(f"invalid configuration validation fixture: {name}")
        if not isinstance(name, str):
            raise ConfigurationError("invalid fixture variable name")
        result[name] = value
    return result
