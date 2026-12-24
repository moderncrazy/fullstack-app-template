import json
import subprocess
import unittest
from unittest.mock import patch

from scripts.setup.health_check import SERVICES, check


class HealthCommandTest(unittest.TestCase):
    @patch("scripts.setup.health_check.subprocess.run")
    def test_compose_health(self, run):
        rows = [dict(Service=s, State="running", Health="healthy") for s in SERVICES]
        for value in [json.dumps(rows), "\n".join(map(json.dumps, rows))]:
            run.return_value.stdout = value
            check(["docker", "compose"])
        for invalid in [[], rows[:-1], rows + [dict(rows[0], State="exited")],
                        rows + [dict(rows[1], Health="starting")]]:
            run.return_value.stdout = json.dumps(invalid)
            with self.assertRaises(SystemExit):
                check(["docker", "compose"])
        run.side_effect = subprocess.CalledProcessError(1, "compose")
        with self.assertRaises(subprocess.CalledProcessError):
            check(["docker", "compose"])
