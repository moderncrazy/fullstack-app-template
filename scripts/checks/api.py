"""Design policy, exact runtime comparison and advisory compatibility checks."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.api.documents import load_contract, validate_document
from scripts.api.operations import operation_issues
from scripts.api.runtime import application, runtime_contract, report_differences
from scripts.api.compatibility import breaking_changes
from scripts.api.schemas import schema_issues
from scripts.api.errors import read_registry, definition_issues, contract_error_issues, public_error_issues
from scripts.api.error_history import historical_issues
from scripts.api.models import source_model_issues
from scripts.api.security import security_issues
from scripts.api.error_sources import error_source_issues
from scripts.wiki.git_context import repository, resolve_base, git, ensure_history
from scripts.wiki.documents import yaml_mapping

CONTRACT = "docs/design/api/openapi.yaml"


def design_issues(document):
    errors = list(validate_document(document))
    if errors:
        yield from errors
        return
    yield from operation_issues(document)
    yield from schema_issues(document)
    yield from security_issues(document)


def compatibility_issues(root, current):
    git_root = repository(root)
    ensure_history(git_root)
    base = resolve_base(git_root)
    if not base:
        return
    content = git(git_root, "show", base + ":" + CONTRACT, check=False)
    if content:
        previous = yaml_mapping(content)
        yield from breaking_changes(previous, current)


def error_policy_issues(root, document):
    entries, issues = read_registry(root)
    yield from issues
    mapping = yaml_mapping((root / "backend/app/infrastructure/errors/module-map.yaml").read_text(encoding="utf-8"))
    yield from definition_issues(entries, mapping)
    yield from contract_error_issues(document, entries)
    yield from public_error_issues(document, entries)
    git_root = repository(root)
    base = resolve_base(git_root)
    yield from historical_issues(git_root, base, entries)
    yield from source_model_issues(root, document)
    yield from error_source_issues(root)


def display(issue, warning=False):
    prefix = ""
    if warning:
        prefix = "warning: "
    print(f"{prefix}{issue.rule}: {issue.path}: {issue.message}", file=sys.stderr)


def main():
    try:
        document = load_contract(ROOT / CONTRACT)
        issues = list(design_issues(document))
        for issue in issues:
            display(issue)
        if "--design" in sys.argv[1:]:
            return int(bool(issues))
        if not issues:
            registry_errors = list(error_policy_issues(ROOT, document))
            for issue in registry_errors:
                display(issue)
            issues.extend(registry_errors)
        runtime = runtime_contract(application(ROOT))
        differences = list(report_differences(document, runtime))
        for message in differences:
            print(message, file=sys.stderr)
        if not issues:
            for issue in compatibility_issues(ROOT, document):
                display(issue, warning=True)
        return int(bool(issues or differences))
    except (ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
