from django.urls import reverse

from bookings.models import Booking


def test_booking_statistics_counts_each_status(
    authenticated_client, booking_factory, user
):
    for status in Booking.Status.values:
        booking_factory(user, status=status)

    response = authenticated_client.get(reverse("bookings:statistics"))

    assert response.status_code == 200
    summary = response.context["summary"]
    assert summary["active_bookings_count"] == 1
    assert summary["cancelled_bookings_count"] == 1
    assert summary["completed_bookings_count"] == 1


def test_booking_statistics_is_public(client, db):
    assert client.get(reverse("bookings:statistics")).status_code == 200
