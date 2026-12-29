"""Exercise version selection without requiring FreeCAD or a native executable."""
import subprocess
import threading
import unittest
from unittest.mock import patch

import Nesting1stRuntime as runtime


class EngineSelection(unittest.TestCase):
    def select(self, *outputs):
        paths = ["local", "package"][:len(outputs)]
        replies = [subprocess.CompletedProcess([], 0, stdout=value)
                   if isinstance(value, str) else value for value in outputs]
        with patch.object(runtime, "_engine_paths", return_value=paths), \
                patch.object(subprocess, "run", side_effect=replies) as probe:
            result = runtime.find_engine()
            self.assertEqual([call.args[0] for call in probe.call_args_list],
                             [[path, "--version"] for path in paths])
            return result

    def test_numeric_order_and_tie_break(self):
        self.assertEqual(self.select("clinesting 1.9", "clinesting 1.10"), ("package", "1.10"))
        self.assertEqual(self.select("clinesting 1.05\n", "clinesting 1.04"), ("local", "1.05"))
        self.assertEqual(self.select("clinesting 1.04", "clinesting 1.4.0"), ("local", "1.04"))
        self.assertEqual(self.select("1.05", "v1.05.1"), ("package", "1.05.1"))

    def test_missing_or_unusable_copy(self):
        self.assertIsNone(self.select())
        self.assertEqual(self.select("clinesting 1.04"), ("local", "1.04"))
        self.assertEqual(self.select(OSError(), "1.05"), ("package", "1.05"))
        self.assertEqual(self.select("1.05", subprocess.TimeoutExpired("probe", 3)), ("local", "1.05"))
        with self.assertRaises(RuntimeError):
            self.select("invalid", subprocess.CalledProcessError(1, "probe"))

    def test_cancelled_before_probe(self):
        stop = threading.Event()
        stop.set()
        with patch.object(runtime, "_engine_paths", return_value=["local"]), \
                patch.object(subprocess, "run") as probe:
            self.assertIsNone(runtime.find_engine(stop))
            probe.assert_not_called()
