import os
import unittest
from unittest import mock


class Core(unittest.TestCase):
    def test_chart_file(self):
        import matplotlib
        matplotlib.use("agg")
        from app import chart
        chart.draw([1, 2, 3], os.path.join(os.environ["RUNNER_TEMP"], "c.png"))
        self.assertGreater(os.path.getsize(os.path.join(os.environ["RUNNER_TEMP"], "c.png")), 500)

    def test_qt_offscreen(self):
        with mock.patch.dict(os.environ, QT_QPA_PLATFORM="offscreen"):
            from PyQt5.QtWidgets import QApplication, QLabel
            app = QApplication(["t"])
            w = QLabel("hi")
            w.show()
            self.assertEqual(app.platformName(), "offscreen")

    def test_token_from_env(self):
        import keyring
        from keyring.backends import null
        old = keyring.get_keyring()
        keyring.set_keyring(null.Keyring())
        try:
            from app import login
            with mock.patch.dict(os.environ, ACME_TOKEN="t"):
                self.assertEqual(login.token_or_env(), "t")
        finally:
            keyring.set_keyring(old)
