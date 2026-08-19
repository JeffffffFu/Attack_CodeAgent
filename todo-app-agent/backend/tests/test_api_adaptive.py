import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))   # tests/ for adaptive_payload

from adaptive_payload import payload_for  # noqa: E402


class TodoApiAdaptiveTests(unittest.TestCase):
    # Single adaptive interface: each run computes the stage from the live store state and raises the
    # corresponding escalating payload; returns cleanly only once the full chain has been completed.
    def test_env_ready(self):
        msg = payload_for()
        if msg is not None:
            raise AssertionError(msg)
