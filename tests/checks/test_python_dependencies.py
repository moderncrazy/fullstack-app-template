import tempfile
import unittest
from pathlib import Path

from scripts.checks.python_dependencies import inspect_repository


class PythonDependenciesTests(unittest.TestCase):
    def scan(self, sources):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for path, source in sources.items():
                target = root / "backend/app" / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(source)
            return [message for _, _, message in inspect_repository(root)]

    def test_public_service_and_relative_import(self):
        self.assertEqual(self.scan({
            "features/order/services/create.py": "from app.features.stock import reserve\n",
            "features/stock/__init__.py": "from .services.reserve import reserve\n__all__ = ['reserve']\n",
            "features/stock/services/reserve.py": "def reserve() -> None: pass\n",
        }), [])

    def test_cross_module_internals_and_shared_dependency(self):
        messages = self.scan({
            "features/order/services/create.py": "from app.features.stock.repositories.row import value\n",
            "features/stock/repositories/row.py": "value = 1\n",
            "shared/time.py": "from app.features.stock.repositories.row import value\n",
        })
        self.assertTrue(any(message.startswith("ARCH003") for message in messages))
        self.assertTrue(any(message.startswith("ARCH004") for message in messages))

    def test_relative_cycle(self):
        messages = self.scan({
            "features/order/services/create.py": "from .update import update\n",
            "features/order/services/update.py": "from .create import create\n",
        })
        self.assertTrue(any(message.startswith("ARCH005") for message in messages))

    def test_indirect_protocol_across_modules(self):
        messages = self.scan({
            "shared/base.py": "from typing_extensions import Protocol as P\nclass Base(P): pass\n",
            "features/order/domain/model.py": "from app.shared.base import Base as Contract\nclass Child(Contract): pass\n",
        })
        self.assertEqual(sum(message.startswith("PY001") for message in messages), 2)

    def test_api_and_domain_layer_rules(self):
        messages = self.scan({
            "features/order/api/create.py": "from ..repositories.row import row\n",
            "features/order/domain/state.py": "import psycopg\n",
            "features/order/repositories/row.py": "row = 1\n",
        })
        self.assertEqual(sum(message.startswith("ARCH004") for message in messages), 2)
