"""Hủy đơn chuyển khoản quá hạn. Đặt cron mỗi 5 phút: python manage.py cancel_expired_orders"""
from django.core.management.base import BaseCommand

from apps.orders.services import cancel_expired_transfers


class Command(BaseCommand):
    help = "Hủy các đơn chuyển khoản đã quá hạn thanh toán và hoàn lại tồn kho."

    def handle(self, *args, **opts):
        n = cancel_expired_transfers()
        self.stdout.write(f"Đã hủy {n} đơn quá hạn.")
