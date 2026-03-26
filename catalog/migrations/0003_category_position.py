from django.db import migrations, models


def populate_category_positions(apps, schema_editor):
    Category = apps.get_model("catalog", "Category")

    for position, category in enumerate(Category.objects.order_by("name", "id"), start=1):
        category.position = position
        category.save(update_fields=["position"])


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0002_alter_product_options_category_updated_at_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="category",
            name="position",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.RunPython(populate_category_positions, migrations.RunPython.noop),
    ]
