from django.contrib.postgres.operations import CreateExtension
from django.db import migrations


class Migration(migrations.Migration):
    """Bật pgvector, nền cho tìm kiếm theo ngữ nghĩa và gợi ý sản phẩm."""

    dependencies = [("core", "0001_initial")]

    operations = [CreateExtension("vector")]
