from django.db import models


class Item(models.Model):
    name = models.CharField(max_length=40)
    sku = models.CharField(max_length=20, default="")  # planted bug: no migration
    price = models.DecimalField(max_digits=8, decimal_places=2)
