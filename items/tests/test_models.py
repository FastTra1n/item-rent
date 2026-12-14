from decimal import Decimal


def test_item_creation_and_booking_relation(item, booking, other_user):
    item.refresh_from_db()
    booking.refresh_from_db()

    assert item.name == "Дрель"
    assert item.owner_id == other_user.pk
    assert item.price == Decimal("250.00")
    assert item.deposit == 500
    assert item.first_day_total == Decimal("750.00")
    assert str(item) == f"[{item.pk}] Дрель"
    assert booking.item_id == item.pk
    assert item.bookings.get() == booking
