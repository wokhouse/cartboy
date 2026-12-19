"""Drive the actual terminal entry point with keyboard lines."""

import subprocess
import sys
import unittest
from pathlib import Path


def play(keys, *flags):
    program = Path(__file__).with_name("screen.py")
    result = subprocess.run(
        [sys.executable, "-B", str(program), *flags],
        input=keys + "q\n",
        check=False,
        capture_output=True,
        text=True,
        timeout=5,
    )
    if result.returncode or result.stderr:
        raise AssertionError(result.stderr)
    return result.stdout.split("2a / ")[1:]


class ScreenTests(unittest.TestCase):
    def test_validation_keyboard(self):
        frames = play("unlock\n\n2\npreheat\nd\n\nlock\n")
        self.assertIn("validation", frames[0])
        self.assertIn("locked", frames[0])
        self.assertIn("mode idle", frames[2])
        self.assertIn("accepted middle", frames[3])
        self.assertIn("unsupported", frames[4])
        self.assertIn("mode select", frames[5])
        self.assertIn("request draw", frames[6])
        self.assertIn("observed power unknown", frames[6])
        self.assertIn("request off", frames[-1])
        self.assertIn("locked", frames[-1])

    def test_virtual_keyboard(self):
        frames = play("unlock\n\nb\n3\n2\npreheat\n+\nx\n\ng\n3\nd\n\nc\n", "--virtual")
        self.assertIn("virtual", frames[0])
        self.assertIn("unavailable", frames[4])
        self.assertIn("accepted low", frames[4])
        self.assertIn("request preheat", frames[6])
        self.assertIn("left 74", frames[7])
        self.assertIn("request off", frames[8])
        self.assertIn("no-link", frames[11])
        self.assertIn("accepted middle", frames[13])
        self.assertIn("request draw", frames[13])
        self.assertIn("cable present", frames[14])
        self.assertIn("request off", frames[14])

    def test_fault_reboot_and_local_service(self):
        frames = play("fault\nr\nservice\n\nunlock\n\nhard\n", "--virtual")
        self.assertIn("mode service", frames[2])
        self.assertIn("mode locked", frames[3])
        self.assertIn("mode idle", frames[6])
        self.assertIn("cause hard", frames[7])


if __name__ == "__main__":
    unittest.main()
