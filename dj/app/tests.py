from django.test import TestCase
from .models import Item
class A(TestCase):
    def test_empty(self): self.assertEqual(Item.objects.count(), 0)
class B(TestCase):
    def test_one(self): Item.objects.create(name="x"); self.assertEqual(Item.objects.count(), 1)
