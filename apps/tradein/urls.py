from django.urls import path

from . import views

app_name = "tradein"

urlpatterns = [
    path("thu-cu-doi-moi/", views.estimate, name="estimate"),
    path("thu-cu-doi-moi/dat-lich/", views.book, name="book"),
    path("thu-cu-doi-moi/lich-hen/<str:code>/", views.booked, name="booked"),
]
