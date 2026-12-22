"""python manage.py import_sqlite db.sqlite3: chép dữ liệu từ database SQLite cũ sang PostgreSQL."""
import tempfile
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connections, transaction

from apps.catalog.models import Product

SOURCE = "sqlite_old"
# Django tự tạo lại content type và quyền; phiên đăng nhập cũ thì bỏ.
EXCLUDE = ["contenttypes", "auth.permission", "sessions"]


class Command(BaseCommand):
    help = "Chép dữ liệu từ file SQLite cũ sang PostgreSQL. Chỉ chạy khi PostgreSQL chưa có dữ liệu."

    def add_arguments(self, parser):
        parser.add_argument("path", help="Đường dẫn file SQLite cũ, ví dụ db.sqlite3")

    def handle(self, *args, path, **opts):
        path = Path(path).resolve()
        if not path.is_file():
            raise CommandError(f"Không tìm thấy file {path}")
        if get_user_model().objects.exists() or Product.objects.exists():
            raise CommandError("PostgreSQL đã có dữ liệu. Hãy dùng database trống (vừa chạy migrate).")
        connections.databases[SOURCE] = connections.configure_settings(
            {"default": {}, SOURCE: {"ENGINE": "django.db.backends.sqlite3", "NAME": path}})[SOURCE]
        try:
            self._check_migrations()
            with tempfile.TemporaryDirectory() as tmp:
                dump = str(Path(tmp) / "data.json")
                call_command("dumpdata", database=SOURCE, output=dump, exclude=EXCLUDE, natural_foreign=True, verbosity=0)
                with transaction.atomic():  # lỗi giữa chừng thì PostgreSQL giữ nguyên như trước khi chạy
                    call_command("flush", interactive=False, verbosity=0)
                    call_command("loaddata", dump, verbosity=opts["verbosity"])
        finally:
            connections[SOURCE].close()
            del connections[SOURCE], connections.databases[SOURCE]
        self.stdout.write(self.style.SUCCESS(
            f"Đã chép {Product.objects.count()} sản phẩm, {get_user_model().objects.count()} tài khoản sang PostgreSQL."))

    def _check_migrations(self):
        """File cũ phải ở đúng phiên bản bảng cuối cùng của bản SQLite, nếu không dữ liệu sẽ lệch cột."""
        from django.db.migrations.recorder import MigrationRecorder

        done = set(MigrationRecorder(connections[SOURCE]).applied_migrations())
        ours = set(MigrationRecorder(connections["default"]).applied_migrations())
        missing = sorted(f"{app}.{name}" for app, name in ours - done - {("core", "0002_pgvector")})
        if missing:
            raise CommandError("File SQLite chưa chạy đủ migration: " + ", ".join(missing))
