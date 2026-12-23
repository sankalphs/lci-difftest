from django.db import migrations, models
class Migration(migrations.Migration):
    dependencies = [("app", "0001_initial")]
    operations = [migrations.AddField("item", "note", models.CharField(max_length=20, null=True))]
