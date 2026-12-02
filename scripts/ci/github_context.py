"""Bind GitHub impact decisions to its actual event and checkout, not user inputs."""
import json
from pathlib import Path

from scripts.ci.git_diff import git


def event_context(environment):
    event = json.loads(Path(environment["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    kind = environment.get("GITHUB_EVENT_NAME")
    if kind == "pull_request":
        pr = event["pull_request"]
        return pr["base"]["ref"], pr["base"]["sha"], pr["head"]["sha"]
    if kind == "push":
        return environment.get("GITHUB_REF_NAME", "unknown"), event.get("before"), None
    if kind == "workflow_dispatch":
        return environment.get("GITHUB_REF_NAME", "unknown"), None, None
    raise ValueError("Unsupported GitHub impact event")


def verify_checkout(root, comparison, environment, source_head):
    if comparison["head"] != environment.get("GITHUB_SHA"):
        raise ValueError("Checked-out SHA differs from GitHub event SHA")
    if environment.get("GITHUB_EVENT_NAME") != "pull_request":
        return
    parents = git(root, "rev-list", "--parents", "-n", "1", comparison["head"]).decode().split()
    if parents[1:] != [comparison["base"], source_head]:
        # The actual candidate merge tree is not bound to this event's base
        # and source. Do not use its diff to narrow the required test set.
        comparison["reliable"] = False
        comparison["fallback_reason"] = "PR candidate parents differ from event base/source"
