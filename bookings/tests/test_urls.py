import pytest
from django.urls import reverse


@pytest.mark.parametrize(
    ("name", "kwargs", "path"),
    [
        ("bookings", None, "/bookings/"),
        ("detail", {"booking_id": 17}, "/bookings/17/"),
        ("booking_create", None, "/bookings/create/"),
        ("booking_update", {"booking_id": 17}, "/bookings/17/edit/"),
        ("booking_cancel", {"booking_id": 17}, "/bookings/17/cancel/"),
        ("statistics", None, "/bookings/statistics/"),
    ],
)
def test_booking_url(name, kwargs, path):
    assert reverse(f"bookings:{name}", kwargs=kwargs) == path
