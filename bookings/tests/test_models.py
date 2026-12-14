from datetime import timedelta

from bookings.models import Booking


def test_booking_creation(booking, item, user, rental_start):
    booking.refresh_from_db()

    assert booking.item == item
    assert booking.user == user
    assert booking.start_date == rental_start
    assert booking.end_date == rental_start + timedelta(days=2)
    assert booking.status == Booking.Status.ACTIVE
    assert str(booking) == (
        f"Аренда #{booking.pk}: {item.name} | {booking.start_date} - "
        f"{booking.end_date} | {user.name} [{booking.get_status_display()}]"
    )


def test_cancel_updates_status(booking):
    booking.cancel()
    booking.refresh_from_db()

    assert booking.status == Booking.Status.CANCELLED
