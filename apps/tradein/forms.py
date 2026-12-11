from datetime import datetime, time, timedelta

from django import forms
from django.conf import settings
from django.utils import timezone

from apps.accounts.forms import clean_phone
from apps.core.forms import StyledForm

SLOTS = [time(h, 0) for h in range(9, 21)]


def date_choices(days=7):
    today = timezone.localdate()
    names = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"]
    return [((today + timedelta(d)).isoformat(), f"{names[(today + timedelta(d)).weekday()]}, {(today + timedelta(d)):%d/%m}")
            for d in range(0, days)]


class BookingForm(StyledForm):
    full_name = forms.CharField(label="Họ tên", max_length=150)
    phone = forms.CharField(label="Số điện thoại", max_length=20)
    store = forms.ChoiceField(label="Cửa hàng")
    date = forms.ChoiceField(label="Ngày")
    slot = forms.ChoiceField(label="Giờ", choices=[(t.strftime("%H:%M"), t.strftime("%H:%M")) for t in SLOTS])
    note = forms.CharField(label="Ghi chú", required=False, max_length=300,
                           widget=forms.TextInput(attrs={"placeholder": "Ví dụ: muốn đổi sang iPhone 16 Pro Max"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["store"].choices = [(a, a) for _, a in settings.STORE["pickup_stores"]]
        self.fields["date"].choices = date_choices()

    def clean_phone(self):
        return clean_phone(self.cleaned_data["phone"])

    def clean(self):
        data = super().clean()
        if data.get("date") and data.get("slot"):
            at = timezone.make_aware(datetime.combine(datetime.fromisoformat(data["date"]).date(),
                                                      datetime.strptime(data["slot"], "%H:%M").time()))
            if at < timezone.now() + timedelta(minutes=30):
                self.add_error("slot", "Vui lòng chọn giờ muộn hơn hiện tại ít nhất 30 phút.")
            data["appointment_at"] = at
        return data
