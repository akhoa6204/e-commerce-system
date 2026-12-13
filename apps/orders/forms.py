from django import forms
from django.conf import settings

from apps.accounts.forms import clean_phone
from apps.core.forms import StyledForm

from .models import Order

CANCEL_REASONS = [
    "Tôi muốn đổi sang phiên bản hoặc màu khác",
    "Tôi đặt nhầm địa chỉ hoặc thông tin nhận hàng",
    "Tìm được giá tốt hơn ở nơi khác",
    "Thời gian giao hàng quá lâu",
    "Tôi không còn nhu cầu mua",
]


class CheckoutForm(StyledForm):
    full_name = forms.CharField(label="Họ và tên", max_length=150)
    phone = forms.CharField(label="Số điện thoại", max_length=20)
    email = forms.EmailField(label="Email nhận thông báo đơn hàng", required=False)

    fulfillment = forms.ChoiceField(choices=Order.Fulfillment.choices, initial="delivery", widget=forms.RadioSelect)
    address_id = forms.CharField(required=False, widget=forms.HiddenInput)
    province = forms.CharField(label="Tỉnh / Thành phố", required=False)
    district = forms.CharField(label="Quận / Huyện", required=False)
    ward = forms.CharField(label="Phường / Xã", required=False)
    street = forms.CharField(label="Số nhà, tên đường", required=False)
    save_address = forms.BooleanField(label="Lưu vào sổ địa chỉ", required=False, initial=True)
    speed = forms.ChoiceField(choices=Order.Speed.choices, initial="standard", widget=forms.RadioSelect)
    store = forms.ChoiceField(label="Cửa hàng", required=False)

    payment_method = forms.ChoiceField(choices=[(Order.Payment.COD, Order.Payment.COD.label), (Order.Payment.BANK, Order.Payment.BANK.label)],
                                       initial="cod", widget=forms.RadioSelect)

    need_invoice = forms.BooleanField(label="Tôi muốn xuất hóa đơn VAT cho đơn hàng này", required=False)
    invoice_type = forms.ChoiceField(choices=[("company", "Công ty"), ("personal", "Cá nhân")], initial="company", required=False, widget=forms.RadioSelect)
    invoice_name = forms.CharField(label="Tên công ty", required=False)
    invoice_tax_code = forms.CharField(label="Mã số thuế", required=False)
    invoice_address = forms.CharField(label="Địa chỉ công ty", required=False)
    invoice_email = forms.EmailField(label="Email nhận hóa đơn điện tử", required=False)

    note = forms.CharField(label="Ghi chú", required=False, widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Ví dụ: gọi trước khi giao, giao giờ hành chính…"}))

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["store"].choices = [(addr, addr) for _, addr in settings.STORE["pickup_stores"]]
        from apps.core.models import store

        self.store_settings = s = store()
        pays = [(v, l) for v, l, on in ((Order.Payment.COD, Order.Payment.COD.label, s.pay_cod),
                                        (Order.Payment.BANK, Order.Payment.BANK.label, s.pay_bank)) if on]
        self.fields["payment_method"].choices = pays or [(Order.Payment.COD, Order.Payment.COD.label)]
        self.fields["payment_method"].initial = self.fields["payment_method"].choices[0][0]
        if not s.company_invoice:
            self.fields["invoice_type"].choices = [("personal", "Cá nhân")]
            self.fields["invoice_type"].initial = "personal"
        self.fields["invoice_address"].widget.attrs["placeholder"] = "Số nhà, đường, phường, quận, tỉnh/thành"

    def clean_phone(self):
        return clean_phone(self.cleaned_data["phone"])

    def clean(self):
        data = super().clean()
        if data.get("fulfillment") == "delivery":
            if not data.get("address_id"):
                for f in ("province", "street"):
                    if not data.get(f):
                        self.add_error(f, "Vui lòng nhập thông tin này.")
            elif self.user and not self.user.addresses.filter(pk=data["address_id"]).exists():
                self.add_error(None, "Địa chỉ không hợp lệ.")
        else:
            if not data.get("store"):
                self.add_error("store", "Vui lòng chọn cửa hàng.")
        limit = self.store_settings.cod_limit
        if data.get("payment_method") == "cod" and limit and getattr(self, "order_total", 0) > limit:
            self.add_error("payment_method", f"Đơn trên {limit:,.0f}đ vui lòng chọn chuyển khoản.".replace(",", "."))
        if data.get("need_invoice") and not data.get("invoice_type"):
            data["invoice_type"] = self.fields["invoice_type"].choices[0][0]
        if data.get("need_invoice"):
            required = ["invoice_name", "invoice_email"] + (["invoice_tax_code", "invoice_address"] if data.get("invoice_type") == "company" else [])
            for f in required:
                if not data.get(f):
                    self.add_error(f, "Vui lòng nhập thông tin này.")
        return data

    def address_text(self):
        d = self.cleaned_data
        if d.get("fulfillment") == "pickup":
            return "", ""
        if d.get("address_id") and self.user:
            a = self.user.addresses.get(pk=d["address_id"])
            return a.full_text, a.province
        return ", ".join(p for p in [d.get("street"), d.get("ward"), d.get("district"), d.get("province")] if p), d.get("province", "")


class CancelOrderForm(StyledForm):
    reason = forms.ChoiceField(choices=[(r, r) for r in CANCEL_REASONS] + [("other", "Lý do khác")], widget=forms.RadioSelect)
    other = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Nhập lý do của bạn…"}))

    def reason_text(self):
        d = self.cleaned_data
        return (d.get("other") or "Lý do khác").strip() if d["reason"] == "other" else d["reason"]
