from django.db.models import Avg, Count, F, Max, Min, Q, Sum
from django.db.models.functions import Round
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import DetailView, ListView

from bookings.models import Booking
from items.models import Item
from users.models import User

from .forms import BookingFilterForm, BookingForm


class BookingListView(ListView):
    model = Booking
    template_name = "bookings/booking_list.html"
    context_object_name = "bookings"
    paginate_by = 5
    allow_empty = True
    extra_context = {
        "page_title": "Список бронирований",
        "page_description": "Просмотр и фильтрация активных бронирований",
    }

    def get_queryset(self):
        self.filter_form = BookingFilterForm(self.request.GET or None)
        self.filter_error = None

        bookings = Booking.objects.active()
        sort = "date"

        if self.filter_form.is_valid():
            filters = self.filter_form.cleaned_data
            booking_date = filters["date"]
            item = filters["item"]
            user = filters["user"]
            sort = filters["sort"] or "date"

            if booking_date:
                bookings = bookings.for_date(booking_date)

            if item is not None:
                bookings = bookings.filter(item=item)

            if user is not None:
                bookings = bookings.filter(user=user)

        elif self.filter_form.is_bound:
            self.filter_error = "Проверьте корректность параметров фильтрации."
            bookings = bookings.none()

        sort_fields = {
            "date": "start_date",
            "date_desc": "-start_date",
            "item": "item__name",
            "user": "user__name",
        }

        return (
            bookings.annotate(
                item_name=F("item__name"),
                user_name=F("user__name"),
            )
            .values(
                "id",
                "item_name",
                "user_name",
                "start_date",
                "end_date",
                "status",
            )
            .order_by(sort_fields[sort], "pk")
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = self.filter_form
        context["error"] = self.filter_error
        context["total_bookings"] = context["paginator"].count
        return context


class BookingNotFoundMixin:
    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except Http404:
            return render(
                request,
                "bookings/booking_detail.html",
                status=404,
            )


class BookingDetailView(BookingNotFoundMixin, DetailView):
    model = Booking
    template_name = "bookings/booking_detail.html"
    context_object_name = "booking"
    pk_url_kwarg = "booking_id"

    def get_queryset(self):
        return Booking.objects.select_related("item", "user")


def booking_create(request):
    if request.method == "POST":
        form = BookingForm(request.POST)

        if form.is_valid():
            item = form.cleaned_data["item"]
            start = form.cleaned_data["start_date"]
            end = form.cleaned_data["end_date"]

            is_booked = (
                Booking.objects.active()
                .filter(
                    item=item,
                    start_date__lte=end,
                    end_date__gte=start,
                )
                .exists()
            )

            if is_booked:
                form.add_error(
                    None,
                    "Вещь уже забронирована на выбранный период.",
                )
            else:
                form.save()
                return redirect("bookings:bookings")
    else:
        today = timezone.localdate()

        form = BookingForm(
            initial={
                "start_date": today,
                "end_date": today,
            },
        )

    return render(
        request,
        "bookings/booking_form.html",
        {"form": form},
    )


def booking_update(request, booking_id):
    try:
        booking = get_object_or_404(
            Booking.objects.active(),
            pk=booking_id,
        )
    except Http404:
        return render(
            request,
            "bookings/booking_detail.html",
            {},
            status=404,
        )

    if request.method == "POST":
        form = BookingForm(
            request.POST,
            instance=booking,
        )

        if form.is_valid():
            item = form.cleaned_data["item"]
            start = form.cleaned_data["start_date"]
            end = form.cleaned_data["end_date"]

            is_booked = (
                Booking.objects.active()
                .filter(
                    item=item,
                    start_date__lte=end,
                    end_date__gte=start,
                )
                .exclude(pk=booking.pk)
                .exists()
            )

            if is_booked:
                form.add_error(
                    None,
                    "Вещь уже забронирована на выбранный период.",
                )
            else:
                form.save()
                return redirect("bookings:bookings")
    else:
        form = BookingForm(instance=booking)

    return render(
        request,
        "bookings/booking_form.html",
        {
            "form": form,
            "booking": booking,
        },
    )


@require_POST
def booking_cancel(request, booking_id):
    try:
        booking = get_object_or_404(
            Booking.objects.active(),
            pk=booking_id,
        )
    except Http404:
        return render(
            request,
            "bookings/booking_detail.html",
            {},
            status=404,
        )

    booking.cancel()

    return redirect("bookings:bookings")


def statistics(request):
    catalog = Item.objects.aggregate(
        items_count=Count("id"),
        avg_price=Round(Avg("price", default=0), 2),
        min_price=Min("price", default=0),
        max_price=Max("price", default=0),
        total_deposit=Sum("deposit", default=0),
    )

    statuses = Booking.objects.aggregate(
        active_bookings_count=Count(
            "id",
            filter=Q(status=Booking.Status.ACTIVE),
        ),
        cancelled_bookings_count=Count(
            "id",
            filter=Q(status=Booking.Status.CANCELLED),
        ),
        completed_bookings_count=Count(
            "id",
            filter=Q(status=Booking.Status.COMPLETED),
        ),
    )

    users_total = User.objects.aggregate(users_count=Count("id"))
    per_item = (
        Item.objects.annotate(
            bookings_count=Count(
                "bookings", filter=Q(bookings__status=Booking.Status.ACTIVE)
            )
        )
        .values("name", "bookings_count")
        .order_by("-bookings_count", "name", "pk")
    )
    popular = per_item.filter(bookings_count__gte=2)
    per_user = (
        User.objects.annotate(
            bookings_count=Count(
                "bookings", filter=Q(bookings__status=Booking.Status.ACTIVE)
            )
        )
        .values("name", "bookings_count")
        .order_by("-bookings_count", "name", "pk")
    )
    top_expensive = Item.objects.order_by("-price", "name", "pk")[:3]

    context = {
        "summary": {
            "items_count": catalog["items_count"],
            "avg_price": catalog["avg_price"],
            "min_price": catalog["min_price"],
            "max_price": catalog["max_price"],
            "total_deposit": catalog["total_deposit"],
            "active_bookings_count": statuses["active_bookings_count"],
            "cancelled_bookings_count": statuses["cancelled_bookings_count"],
            "completed_bookings_count": statuses["completed_bookings_count"],
            "users_count": users_total["users_count"],
        },
        "per_item": per_item,
        "popular": popular,
        "per_user": per_user,
        "top_expensive": top_expensive,
    }

    return render(request, "bookings/statistics.html", context)
