from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from bookings.models import Booking
from items.models import Item


@pytest.fixture
def user_password():
    return "zul)w?sSR9gi0–;EaCho"


@pytest.fixture
def user(db, django_user_model, user_password):
    return django_user_model.objects.create_user(
        username="renter_a",
        name="Анна",
        email="renter-a@example.com",
        phone="1234567890",
        password=user_password,
    )


@pytest.fixture
def other_user(db, django_user_model, user_password):
    return django_user_model.objects.create_user(
        username="renter_b",
        name="Олег",
        email="renter-b@example.com",
        phone="1234567891",
        password=user_password,
    )


@pytest.fixture
def item(other_user):
    return Item.objects.create(
        name="Дрель",
        owner=other_user,
        price=Decimal("250.00"),
        deposit=500,
    )


@pytest.fixture
def rental_start():
    return timezone.localdate() + timedelta(days=7)


@pytest.fixture
def booking_factory(db, item, rental_start):
    def create(renter, *, start=None, end=None, status=Booking.Status.ACTIVE):
        start = rental_start if start is None else start
        end = start + timedelta(days=2) if end is None else end
        return Booking.objects.create(
            user=renter,
            item=item,
            start_date=start,
            end_date=end,
            status=status,
        )

    return create


@pytest.fixture
def booking(booking_factory, user):
    return booking_factory(user)


@pytest.fixture
def other_booking(booking_factory, other_user, rental_start):
    return booking_factory(other_user, start=rental_start + timedelta(days=7))


@pytest.fixture
def authenticated_client(client, user):
    client.force_login(user)
    return client
