from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("", views.account_home, name="home"),
    path("dang-nhap/", views.LoginView.as_view(), name="login"),
    path("dang-ky/", views.RegisterView.as_view(), name="register"),
    path("dang-xuat/", views.logout_view, name="logout"),
    path("quen-mat-khau/", views.ForgotPasswordView.as_view(), name="forgot_password"),
    path("xac-nhan-email/<str:token>/", views.verify_email, name="verify_email"),
    path("gui-lai-xac-nhan/", views.resend_verification, name="resend_verification"),
    path("thong-tin/", views.profile, name="profile"),
    path("doi-mat-khau/", views.change_password, name="change_password"),
    path("dia-chi/", views.addresses, name="addresses"),
    path("hoa-don/", views.invoices, name="invoices"),
    path("ma-giam-gia/", views.saved_coupons, name="coupons"),
    path("dia-chi/them/", views.AddressCreateView.as_view(), name="address_create"),
    path("dia-chi/<int:pk>/sua/", views.AddressUpdateView.as_view(), name="address_update"),
    path("dia-chi/<int:pk>/xoa/", views.AddressDeleteView.as_view(), name="address_delete"),
    path("dia-chi/<int:pk>/mac-dinh/", views.address_make_default, name="address_default"),
    path("hoa-don/them/", views.InvoiceCreateView.as_view(), name="invoice_create"),
    path("hoa-don/<int:pk>/sua/", views.InvoiceUpdateView.as_view(), name="invoice_update"),
    path("hoa-don/<int:pk>/xoa/", views.InvoiceDeleteView.as_view(), name="invoice_delete"),
]
