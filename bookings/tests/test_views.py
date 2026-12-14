from datetime import timedelta

import pytest
from django.core.exceptions import NON_FIELD_ERRORS
from django.urls import reverse
from pytest_django.asserts import assertRedirects

from bookings.models import Booking


def booking_url(name, booking):
    return reverse(f"bookings:{name}", kwargs={"booking_id": booking.pk})


def booking_data(booking, shift_days=0):
    shift = timedelta(days=shift_days)
    return {
        "item": booking.item_id,
        "start_date": (booking.start_date + shift).isoformat(),
        "end_date": (booking.end_date + shift).isoformat(),
    }


def test_bookings_list_shows_only_own_active_bookings(
    authenticated_client,
    booking,
    other_booking,
    booking_factory,
    user,
):
    start = booking.end_date + timedelta(days=1)
    second = booking_factory(user, start=start)
    booking_factory(user, start=start, status=Booking.Status.CANCELLED)

    response = authenticated_client.get(reverse("bookings:bookings"))

    assert response.status_code == 200
    ids = {row["id"] for row in response.context["page_obj"]}
    assert ids == {booking.pk, second.pk}
    assert other_booking.pk not in ids
    assert response.context["total_bookings"] == 2


def test_second_user_sees_own_booking(client, booking, other_booking, other_user):
    client.force_login(other_user)

    response = client.get(reverse("bookings:bookings"))

    assert response.status_code == 200
    assert [row["id"] for row in response.context["page_obj"]] == [other_booking.pk]


def test_bookings_list_filters_sorts_and_paginates(
    authenticated_client,
    booking_factory,
    user,
    item,
    rental_start,
):
    for offset in range(6):
        day = rental_start + timedelta(days=offset)
        booking_factory(user, start=day, end=day)

    url = reverse("bookings:bookings")
    filters = {"item": item.pk, "sort": "date_desc"}
    first = authenticated_client.get(url, filters)
    second = authenticated_client.get(url, {**filters, "page": 2})

    assert first.status_code == second.status_code == 200
    assert len(first.context["page_obj"]) == 5
    assert second.context["page_obj"].number == 2
    assert [row["start_date"] for row in second.context["page_obj"]] == [rental_start]
    assert second.context["total_bookings"] == 6


def test_owner_can_open_booking(authenticated_client, booking, item):
    response = authenticated_client.get(booking_url("detail", booking))

    assert response.status_code == 200
    assert response.context["booking"] == booking
    assert response.context["booking"].item == item


def test_missing_booking_returns_404(authenticated_client, booking):
    url = booking_url("detail", booking)
    booking.delete()

    assert authenticated_client.get(url).status_code == 404


@pytest.mark.parametrize(
    "route",
    ["bookings", "detail", "booking_create", "booking_update", "booking_cancel"],
)
def test_guest_is_redirected_to_login(client, booking, route):
    if route in {"bookings", "booking_create"}:
        url = reverse(f"bookings:{route}")
    else:
        url = booking_url(route, booking)

    response = client.post(url) if route == "booking_cancel" else client.get(url)
    target = f"{reverse('users:login')}?next={url}"

    assertRedirects(response, target, fetch_redirect_response=False)
    booking.refresh_from_db()
    assert booking.status == Booking.Status.ACTIVE


def test_user_cannot_open_another_users_booking(authenticated_client, other_booking):
    assert (
        authenticated_client.get(booking_url("detail", other_booking)).status_code
        == 404
    )


def test_user_cannot_edit_another_users_booking(authenticated_client, other_booking):
    url = booking_url("booking_update", other_booking)
    original_dates = (other_booking.start_date, other_booking.end_date)

    assert authenticated_client.get(url).status_code == 404
    response = authenticated_client.post(url, booking_data(other_booking, shift_days=1))

    assert response.status_code == 404
    other_booking.refresh_from_db()
    assert (other_booking.start_date, other_booking.end_date) == original_dates


def test_user_cannot_cancel_another_users_booking(authenticated_client, other_booking):
    response = authenticated_client.post(booking_url("booking_cancel", other_booking))

    assert response.status_code == 404
    other_booking.refresh_from_db()
    assert other_booking.status == Booking.Status.ACTIVE


def test_create_assigns_current_user(
    authenticated_client, user, other_user, item, rental_start
):
    response = authenticated_client.post(
        reverse("bookings:booking_create"),
        {
            "item": item.pk,
            "start_date": rental_start.isoformat(),
            "end_date": rental_start.isoformat(),
            "user": other_user.pk,
        },
    )

    assertRedirects(
        response, reverse("bookings:bookings"), fetch_redirect_response=False
    )
    created = Booking.objects.get(item=item)
    assert created.user_id == user.pk
    assert created.start_date == created.end_date == rental_start


def test_create_rejects_overlap_with_other_users_booking(
    authenticated_client, other_booking
):
    count = Booking.objects.count()
    response = authenticated_client.post(
        reverse("bookings:booking_create"),
        booking_data(other_booking),
    )

    assert response.status_code == 200
    assert response.context["form"].has_error(NON_FIELD_ERRORS, "overlap")
    assert Booking.objects.count() == count


def test_owner_can_edit_booking_without_changing_owner(
    authenticated_client, booking, user
):
    count = Booking.objects.count()
    new_start = booking.start_date + timedelta(days=1)
    new_end = booking.end_date + timedelta(days=1)

    response = authenticated_client.post(
        booking_url("booking_update", booking),
        booking_data(booking, shift_days=1),
    )

    assertRedirects(
        response, reverse("bookings:bookings"), fetch_redirect_response=False
    )
    booking.refresh_from_db()
    assert (booking.start_date, booking.end_date) == (new_start, new_end)
    assert booking.user_id == user.pk
    assert Booking.objects.count() == count


def test_cancel_accepts_post_and_rejects_get(authenticated_client, booking):
    url = booking_url("booking_cancel", booking)

    assert authenticated_client.get(url).status_code == 405
    booking.refresh_from_db()
    assert booking.status == Booking.Status.ACTIVE

    response = authenticated_client.post(url)

    assertRedirects(
        response, reverse("bookings:bookings"), fetch_redirect_response=False
    )
    booking.refresh_from_db()
    assert booking.status == Booking.Status.CANCELLED


@pytest.mark.parametrize("status", [Booking.Status.CANCELLED, Booking.Status.COMPLETED])
def test_owner_cannot_cancel_inactive_booking(
    authenticated_client, booking_factory, user, status
):
    booking = booking_factory(user, status=status)

    response = authenticated_client.post(booking_url("booking_cancel", booking))

    assert response.status_code == 404
    booking.refresh_from_db()
    assert booking.status == status
