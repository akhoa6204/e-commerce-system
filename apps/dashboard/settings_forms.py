from django import forms

from apps.core.forms import StyledModelForm
from apps.core.models import StoreSettings


class InfoForm(StyledModelForm):
    news_in_menu = forms.BooleanField(label="Mục Tin tức trên menu", required=False)

    class Meta:
        model = StoreSettings
        fields = ["name", "domain", "hotline", "email", "address", "tax_code", "opening_hours",
                  "announcement_on", "announcement_text", "maintenance"]


class PaymentForm(StyledModelForm):
    class Meta:
        model = StoreSettings
        fields = ["pay_bank", "pay_cod", "cod_limit", "company_invoice", "invoice_series"]

    def clean(self):
        data = super().clean()
        if not data.get("pay_bank") and not data.get("pay_cod"):
            raise forms.ValidationError("Cần bật ít nhất một phương thức thanh toán.")
        return data


class ShippingForm(StyledModelForm):
    class Meta:
        model = StoreSettings
        fields = ["standard_fee", "express_fee", "free_ship_threshold"]
