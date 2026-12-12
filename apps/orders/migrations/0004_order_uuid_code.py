import uuid

from django.db import migrations, models


def fill_uuid(apps, schema_editor):
    """Đơn cũ mỗi đơn một UUID riêng (default trong AddField chỉ sinh một giá trị cho cả bảng)."""
    Order = apps.get_model("orders", "Order")
    for pk in Order.objects.values_list("pk", flat=True):
        Order.objects.filter(pk=pk).update(uuid=uuid.uuid4())


class Migration(migrations.Migration):

    dependencies = [
        ("orders", "0003_order_review_invited_at"),
    ]

    operations = [
        migrations.AddField(
            model_name="order", name="uuid",
            field=models.UUIDField(editable=False, null=True, verbose_name="UUID"),
        ),
        migrations.RunPython(fill_uuid, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="order", name="uuid",
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, verbose_name="UUID"),
        ),
        migrations.AlterField(
            model_name="order", name="code",
            field=models.CharField(blank=True, max_length=32, unique=True, verbose_name="Mã đơn"),
        ),
    ]
