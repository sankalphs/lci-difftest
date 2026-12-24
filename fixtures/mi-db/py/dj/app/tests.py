from django.test import TestCase


class T(TestCase):
    def test_item(self):
        from app.models import Item
        Item.objects.create(name="x")
