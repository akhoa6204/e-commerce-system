"""Chạy mỗi phút bằng cron:  * * * * * cd /srv/app && python manage.py send_campaigns"""
from django.core.management.base import BaseCommand

from apps.marketing import sending


class Command(BaseCommand):
    help = "Gửi chiến dịch đến hạn theo lô, mời đánh giá đơn đã giao và nhắc giỏ hàng bị bỏ quên."

    def add_arguments(self, parser):
        parser.add_argument("--no-auto", action="store_true", help="Chỉ gửi chiến dịch, bỏ qua email tự động")

    def handle(self, *args, **opts):
        sent = sending.run_campaigns()
        msg = f"Chiến dịch: {sent} email"
        if not opts["no_auto"]:
            msg += f" · mời đánh giá: {sending.review_invites()} · nhắc giỏ hàng: {sending.cart_reminders()}"
        self.stdout.write(msg)
