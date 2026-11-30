import unittest

from scripts.checks.configuration import python_violations


class ConfigurationRules(unittest.TestCase):
    def test_python_environment_access_is_rejected(self):
        self.assertEqual(python_violations("import os as system\nx = system.getenv('TOKEN')\ny = system.environ['X']\n"), [2, 3])
        self.assertEqual(python_violations("from os import getenv as read\nx = read('TOKEN')"), [1])

    def test_non_environment_os_operation_is_allowed(self):
        self.assertEqual(python_violations("import os\nos.utime('file', (1, 1))"), [])
