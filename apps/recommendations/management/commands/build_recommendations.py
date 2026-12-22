"""python manage.py build_recommendations: cập nhật vector sản phẩm, cặp mua cùng và dọn lượt xem cũ."""
from django.core.management.base import BaseCommand, CommandError

from apps.recommendations.building import build_embeddings, build_pairs
from apps.recommendations.tracking import KEEP_DAYS, delete_old


class Command(BaseCommand):
    help = "Cập nhật dữ liệu tìm kiếm và gợi ý. Lần đầu sẽ tải model về máy."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Tính lại vector của mọi sản phẩm")

    def handle(self, *args, **opts):
        self.stdout.write(f"Cặp mua cùng: {build_pairs()}")
        self.stdout.write(f"Lượt xem quá {KEEP_DAYS} ngày đã xoá: {delete_old()}")
        try:
            n = build_embeddings(force=opts["force"])
        except Exception as e:  # noqa: BLE001
            raise CommandError(f"Không tính được vector ({type(e).__name__}: {e}). Tìm kiếm vẫn chạy bằng từ khoá.") from e
        self.stdout.write(self.style.SUCCESS(f"Vector đã tính: {n}"))
