import unittest
from orders import repo

class Repo(unittest.TestCase):
    def test_roundtrip(self):
        i = repo.create("a@example.invalid", 1250)
        self.assertEqual(repo.get(i), {"id": i, "total": 12.5, "status": "new"})
    def test_order(self):  # planted: by_status sorts DESC
        a, b = repo.create("b@example.invalid", 1), repo.create("b@example.invalid", 2)
        got = [x for x in repo.by_status("new") if x in (a, b)]
        self.assertEqual(got, [a, b])
    def test_first_id(self):  # needs a fresh database
        self.assertLess(repo.create("c@example.invalid", 3), 10)
