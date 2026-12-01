"""Current Wiki index. All consumers use the same document parser."""
from collections import Counter
from pathlib import Path

from .documents import WIKI_ROOT, ROOT_PAGES, Issue, parse_document


class KnowledgeIndex:
    def __init__(self, root, documents, issues):
        self.root = Path(root).resolve()
        self.documents = documents
        self.issues = issues
        self.by_id = {}
        self.by_path = {}
        self.build()

    def build(self):
        counts = Counter()
        for document in self.documents:
            self.by_path[document.path] = document
            self.issues.extend(document.issues)
            identifier = document.identifier
            if not isinstance(identifier, str) or not identifier:
                continue
            counts[identifier] += 1
            if counts[identifier] == 1:
                self.by_id[identifier] = document
            else:
                self.issues.append(Issue("WIKI003", document.path, 1, "duplicate ID " + identifier))

    @classmethod
    def load(cls, root):
        root = Path(root).resolve()
        directory = root / WIKI_ROOT
        documents = []
        issues = []
        for name in sorted(ROOT_PAGES):
            if not (directory / name).is_file():
                issues.append(Issue("WIKI001", WIKI_ROOT + "/" + name, 1, "missing root page"))
        for path in sorted(directory.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            if relative == WIKI_ROOT + "/module-map.yaml":
                continue
            if path.suffix != ".md":
                issues.append(Issue("WIKI001", relative, 1, "unexpected Wiki file"))
                continue
            documents.append(parse_document(relative, path.read_text(encoding="utf-8")))
        return cls(root, documents, issues)

    def active_ids(self):
        return {name for name, document in self.by_id.items() if document.status == "active"}

    def select(self, module=None, kind=None, status="active"):
        for identifier, document in sorted(self.by_id.items()):
            data = document.metadata
            if module and data.get("module") != module:
                continue
            if kind and data.get("type") != kind:
                continue
            if status != "all" and document.status != status:
                continue
            yield document
