from django.contrib import admin

from .models import BankTransaction


@admin.register(BankTransaction)
class BankTransactionAdmin(admin.ModelAdmin):
    list_display = ["sepay_id", "gateway", "amount", "code", "order", "result", "received_at"]
    search_fields = ["code", "content", "reference_code"]
