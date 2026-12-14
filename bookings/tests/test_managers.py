from datetime import timedelta

import pytest

from bookings.models import Booking


@pytest.mark.parametrize("method", ["active", "cancelled", "completed"])
def test_status_helpers(method, booking_factory, user):
    bookings = {
        status: booking_factory(user, status=status) for status in Booking.Status.values
    }

    assert list(getattr(Booking.objects, method)()) == [bookings[method]]


@pytest.mark.parametrize(
    ("offset", "expected"),
    [(-1, False), (0, True), (2, True), (3, False)],
)
def test_for_date_checks_both_period_boundaries(
    booking, rental_start, offset, expected
):
    selected_date = rental_start + timedelta(days=offset)

    assert (
        Booking.objects.for_date(selected_date).filter(pk=booking.pk).exists()
        is expected
    )


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (Booking.Status.ACTIVE, True),
        (Booking.Status.CANCELLED, False),
        (Booking.Status.COMPLETED, False),
    ],
)
def test_only_active_bookings_block_item(status, expected, booking_factory, user, item):
    booking = booking_factory(user, status=status)
    occupied = Booking.objects.active().for_date(booking.start_date).filter(item=item)

    assert occupied.exists() is expected
