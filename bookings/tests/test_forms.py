from datetime import timedelta

import pytest
from django.core.exceptions import NON_FIELD_ERRORS
from django.utils import timezone

from bookings.forms import BookingForm
from bookings.models import Booking


def test_booking_form_accepts_free_period(item, rental_start):
    form = BookingForm(
        data={"item": item.pk, "start_date": rental_start, "end_date": rental_start},
    )

    assert form.is_valid(), form.errors


def test_booking_form_rejects_past_date(item):
    yesterday = timezone.localdate() - timedelta(days=1)
    form = BookingForm(
        data={"item": item.pk, "start_date": yesterday, "end_date": yesterday},
    )

    assert not form.is_valid()
    assert "start_date" in form.errors


def test_booking_form_rejects_end_before_start(item, rental_start):
    form = BookingForm(
        data={
            "item": item.pk,
            "start_date": rental_start + timedelta(days=1),
            "end_date": rental_start,
        }
    )

    assert not form.is_valid()
    assert "end_date" in form.errors


def test_booking_form_rejects_overlap_at_period_boundary(booking):
    form = BookingForm(
        data={
            "item": booking.item_id,
            "start_date": booking.end_date,
            "end_date": booking.end_date + timedelta(days=2),
        }
    )

    assert not form.is_valid()
    assert form.has_error(NON_FIELD_ERRORS, "overlap")


@pytest.mark.parametrize("status", [Booking.Status.CANCELLED, Booking.Status.COMPLETED])
def test_booking_form_ignores_inactive_booking(booking_factory, user, status):
    booking = booking_factory(user, status=status)
    form = BookingForm(
        data={
            "item": booking.item_id,
            "start_date": booking.start_date,
            "end_date": booking.end_date,
        }
    )

    assert form.is_valid(), form.errors


def test_booking_form_allows_unchanged_dates_on_edit(booking):
    form = BookingForm(
        instance=booking,
        data={
            "item": booking.item_id,
            "start_date": booking.start_date,
            "end_date": booking.end_date,
        },
    )

    assert form.is_valid(), form.errors
