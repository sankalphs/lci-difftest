import os
import socket
import tempfile
import unittest


class ControlSocketTest(unittest.TestCase):
    def test_two_clients_share_one_control_socket(self):
        with tempfile.TemporaryDirectory(prefix=self.id() + "-") as d:
            path = os.path.join(d, "control.sock")
            print("DIFF::len=%d" % len(path))
            with socket.socket(socket.AF_UNIX) as s:
                s.bind(path)
                s.listen()
