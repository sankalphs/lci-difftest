from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [migrations.CreateModel("Item", [("id", models.AutoField(primary_key=True, serialize=False, auto_created=True, verbose_name="ID")), ("name", models.CharField(max_length=20))])]
