"""One planted bug per class; the workflow runs them one by one."""
import os
import subprocess
import sys
import unittest


class TkDisplay(unittest.TestCase):         # no xvfb-run in the workflow
    def test(self):
        import tkinter as tk
        from app.window import Counter
        root = tk.Tk()
        c = Counter(root)
        c.click()
        self.assertEqual(c.label.cget("text"), "1")
        root.destroy()


class TkFallback(unittest.TestCase):        # the mode without a display is broken
    def test(self):
        from app.window import main
        self.assertEqual(main(), "1")


class PlotShow(unittest.TestCase):          # plt.show() left in the code: no effect without a display
    def test(self):
        code = "from app.chart import report; import os; report([1, 2], os.environ['RUNNER_TEMP'] + '/r.png')"
        subprocess.run([sys.executable, "-c", code], check=True, timeout=20)


class PlotBackend(unittest.TestCase):       # correct on GitHub: agg is the backend without a display
    def test(self):
        from app import chart
        import matplotlib.pyplot as plt
        plt.figure()
        self.assertEqual(chart.backend(), "agg")


class PlotInteractive(unittest.TestCase):   # wants a window
    def test(self):
        import matplotlib.pyplot as plt
        plt.figure()
        self.assertNotEqual(plt.get_backend().lower(), "agg")


class QtPlatform(unittest.TestCase):        # QT_QPA_PLATFORM=offscreen is missing
    def test(self):
        from PyQt5.QtWidgets import QApplication
        self.assertTrue(QApplication(["t"]).platformName())


class QtClipboard(unittest.TestCase):       # offscreen, but the copy goes nowhere else
    def test(self):
        code = "from PyQt5.QtWidgets import QApplication as A; a=A(['t']); a.clipboard().setText('ci'); print(a.platformName())"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


class GameDisplay(unittest.TestCase):       # SDL_VIDEODRIVER=dummy is missing
    def test(self):
        import pygame
        pygame.display.init()
        print("DIFF::sdl_video=" + pygame.display.get_driver())
        self.assertIn(pygame.display.get_driver(), ("x11", "wayland"))


class GameSound(unittest.TestCase):         # SDL_AUDIODRIVER=dummy is missing
    def test(self):
        import pygame
        pygame.mixer.init()
        self.assertTrue(pygame.mixer.get_init())


class KeyringMissing(unittest.TestCase):    # no keyring on a runner, token() has no fallback
    def test(self):
        from app import login
        login.login("ci", "x")
        self.assertEqual(login.token("ci"), "x")


class NotLoggedIn(unittest.TestCase):       # correct on GitHub: nobody is logged in there
    def test(self):
        from app import login
        self.assertEqual(login.whoami(), "not logged in")


class Browser(unittest.TestCase):           # the tool opens the documentation in a browser
    def test(self):
        import webbrowser
        self.assertTrue(webbrowser.open("https://example.invalid/docs"))


class Screenshot(unittest.TestCase):        # a picture of the screen for the report
    def test(self):
        from PIL import ImageGrab
        im = ImageGrab.grab()
        self.assertGreater(im.size[0], 100)


class Notify(unittest.TestCase):            # desktop notification at the end of a job
    def test(self):
        from jeepney import DBusAddress, new_method_call
        from jeepney.io.blocking import open_dbus_connection
        c = open_dbus_connection(bus="SESSION")
        a = DBusAddress("/org/freedesktop/Notifications", "org.freedesktop.Notifications", "org.freedesktop.Notifications")
        c.send_and_get_reply(new_method_call(a, "Notify", "susssasa{sv}i", ("lj", 0, "", "build done", "", [], {}, 1)), timeout=10)
