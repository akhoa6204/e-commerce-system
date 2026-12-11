import re

from django import forms
from django.contrib.auth import authenticate, password_validation

from apps.core.forms import StyledForm, StyledModelForm

from .models import Address, InvoiceProfile, User

PHONE_RE = re.compile(r"^(0|\+84)\d{9,10}$")


def clean_phone(value: str) -> str:
    value = (value or "").replace(" ", "").replace(".", "")
    if value and not PHONE_RE.match(value):
        raise forms.ValidationError("Số điện thoại không hợp lệ.")
    return value


class LoginForm(StyledForm):
    username = forms.CharField(label="Email hoặc số điện thoại", widget=forms.TextInput(attrs={"autofocus": True, "autocomplete": "username"}))
    password = forms.CharField(label="Mật khẩu", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
    remember = forms.BooleanField(label="Ghi nhớ đăng nhập", required=False, initial=True)

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user = None
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        if data.get("username") and data.get("password"):
            self.user = authenticate(self.request, username=data["username"], password=data["password"])
            if not self.user:
                raise forms.ValidationError("Email/số điện thoại hoặc mật khẩu không đúng.")
        return data


class PasswordPairMixin:
    def clean(self):
        data = super().clean()
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Mật khẩu nhập lại không khớp.")
        if p1:
            if not (re.search(r"[A-Za-z]", p1) and re.search(r"\d", p1)):
                self.add_error("password1", "Mật khẩu cần có cả chữ và số.")
            try:
                password_validation.validate_password(p1, getattr(self, "user_for_validation", None))
            except forms.ValidationError as e:
                self.add_error("password1", e)
        return data


class RegisterForm(PasswordPairMixin, StyledModelForm):
    password1 = forms.CharField(label="Mật khẩu", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                                help_text="Tối thiểu 8 ký tự, gồm chữ và số")
    password2 = forms.CharField(label="Nhập lại mật khẩu", strip=False, widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    agree = forms.BooleanField(label="Tôi đồng ý với Điều khoản sử dụng và Chính sách bảo mật",
                               error_messages={"required": "Bạn cần đồng ý với điều khoản để tạo tài khoản."})

    class Meta:
        model = User
        fields = ["full_name", "phone", "email", "marketing_opt_in"]
        labels = {"marketing_opt_in": "Nhận thông tin khuyến mãi qua email"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["phone"].required = True

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Email đã được sử dụng.")
        return email

    def clean_phone(self):
        phone = clean_phone(self.cleaned_data["phone"])
        if User.objects.filter(phone=phone).exists():
            raise forms.ValidationError("Số điện thoại đã được sử dụng.")
        return phone

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user


class ProfileForm(StyledModelForm):
    class Meta:
        model = User
        fields = ["full_name", "birthday", "phone", "email", "gender", "marketing_opt_in"]
        widgets = {
            "birthday": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
            "gender": forms.RadioSelect,
        }
        labels = {"marketing_opt_in": "Nhận thông tin khuyến mãi qua email"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["gender"].choices = User.Gender.choices
        self.fields["gender"].required = False

    def clean_phone(self):
        phone = clean_phone(self.cleaned_data["phone"])
        if phone and User.objects.filter(phone=phone).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Số điện thoại đã được sử dụng.")
        return phone

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Email đã được sử dụng.")
        return email


class ChangePasswordForm(PasswordPairMixin, StyledForm):
    old_password = forms.CharField(label="Mật khẩu hiện tại", strip=False, widget=forms.PasswordInput)
    password1 = forms.CharField(label="Mật khẩu mới", strip=False, widget=forms.PasswordInput, help_text="Tối thiểu 8 ký tự, gồm chữ và số")
    password2 = forms.CharField(label="Nhập lại mật khẩu mới", strip=False, widget=forms.PasswordInput)

    def __init__(self, user, *args, **kwargs):
        self.user_for_validation = user
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        value = self.cleaned_data["old_password"]
        if not self.user_for_validation.check_password(value):
            raise forms.ValidationError("Mật khẩu hiện tại không đúng.")
        return value


class ForgotEmailForm(StyledForm):
    email = forms.EmailField(label="Email", widget=forms.EmailInput(attrs={"autofocus": True}))


class ResetCodeForm(StyledForm):
    code = forms.RegexField(label="Mã xác thực", regex=r"^\d{6}$", error_messages={"invalid": "Mã gồm 6 chữ số."})


class SetPasswordForm(PasswordPairMixin, StyledForm):
    password1 = forms.CharField(label="Mật khẩu mới", strip=False, widget=forms.PasswordInput, help_text="Tối thiểu 8 ký tự, gồm chữ và số")
    password2 = forms.CharField(label="Nhập lại mật khẩu mới", strip=False, widget=forms.PasswordInput)


class AddressForm(StyledModelForm):
    class Meta:
        model = Address
        fields = ["full_name", "phone", "province", "district", "ward", "street", "label", "is_default"]
        widgets = {"label": forms.RadioSelect}
        labels = {"is_default": "Đặt làm địa chỉ mặc định"}

    def clean_phone(self):
        return clean_phone(self.cleaned_data["phone"])


class InvoiceProfileForm(StyledModelForm):
    class Meta:
        model = InvoiceProfile
        fields = ["company_name", "tax_code", "email", "address"]

    def clean_tax_code(self):
        value = self.cleaned_data["tax_code"].replace(" ", "")
        if not re.match(r"^\d{10}(-\d{3})?$", value):
            raise forms.ValidationError("Mã số thuế gồm 10 hoặc 13 chữ số.")
        return value
