from django.urls import path

from . import views

app_name = "bookings"

urlpatterns = [
    path("", views.BookingListView.as_view(), name="bookings"),
    path("<int:booking_id>/", views.BookingDetailView.as_view(), name="detail"),
    path("create/", views.BookingCreateView.as_view(), name="booking_create"),
    path(
        "<int:booking_id>/edit/",
        views.BookingUpdateView.as_view(),
        name="booking_update",
    ),
    path("<int:booking_id>/cancel/", views.booking_cancel, name="booking_cancel"),
    path("statistics/", views.statistics, name="statistics"),
]
