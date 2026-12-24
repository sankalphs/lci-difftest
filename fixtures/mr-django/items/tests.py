from django.test import TestCase

from .models import Item


class ItemTests(TestCase):
    def test_health(self):
        self.assertEqual(self.client.get("/health/").json(), {"ok": True, "n": 0})

    def test_order(self):
        for n in ("b", "B", "a"):
            Item.objects.create(name=n, price=1)
        self.assertEqual([i.name for i in Item.objects.order_by("name")], ["B", "a", "b"])  # planted: sqlite order


class PageTests(TestCase):
    def test_index(self):
        self.assertContains(self.client.get("/"), "")
