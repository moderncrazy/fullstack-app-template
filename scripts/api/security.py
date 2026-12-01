"""Check named security requirements without deciding authentication policy."""
from .documents import Issue, dereference
from .operations import operations


def requirement_issues(requirements, schemes, location):
    if not isinstance(requirements, list):
        yield Issue("API017", location, "security must be an array")
        return
    for requirement in requirements:
        if not isinstance(requirement, dict):
            yield Issue("API017", location, "security requirement must be an object")
            continue
        for name, scopes in requirement.items():
            if name not in schemes:
                yield Issue("API017", location, "unknown security scheme " + name)
            if not isinstance(scopes, list) or any(not isinstance(scope, str) for scope in scopes):
                yield Issue("API017", location, "security scopes must be strings")


def security_issues(document):
    schemes = document.get("components", {}).get("securitySchemes", {})
    if "security" in document:
        yield from requirement_issues(document["security"], schemes, "/security")
    for path, method, operation, _ in operations(document):
        if "security" in operation:
            yield from requirement_issues(operation["security"], schemes, method.upper() + " " + path)
