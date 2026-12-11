from django.db import models


class BankTransaction(models.Model):
    """Giao dịch ngân hàng SePay báo về qua webhook. Lưu lại để đối soát và chống xử lý trùng."""

    sepay_id = models.BigIntegerField("Mã giao dịch SePay", unique=True)
    gateway = models.CharField("Ngân hàng", max_length=60, blank=True)
    account_number = models.CharField(max_length=40, blank=True)
    transfer_type = models.CharField(max_length=5, default="in")
    amount = models.DecimalField(max_digits=14, decimal_places=0)
    content = models.TextField(blank=True)
    code = models.CharField(max_length=60, blank=True)
    reference_code = models.CharField(max_length=60, blank=True)
    transaction_date = models.DateTimeField(null=True, blank=True)
    order = models.ForeignKey("orders.Order", null=True, blank=True, on_delete=models.SET_NULL, related_name="bank_transactions")
    result = models.CharField("Kết quả xử lý", max_length=255, blank=True)
    raw = models.JSONField(default=dict)
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]
        verbose_name = "Giao dịch chuyển khoản"
        verbose_name_plural = "Giao dịch chuyển khoản"

    def __str__(self):
        return f"{self.gateway} {self.amount} {self.code or self.content[:30]}"
