from django.db import models
class Item(models.Model):
    name = models.CharField(max_length=20)
    note = models.CharField(max_length=20, null=True)
    qty = models.IntegerField(default=0)
