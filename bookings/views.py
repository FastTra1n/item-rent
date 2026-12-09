from django.db.models import Avg, Count, F, Max, Min, Q, Sum
from django.db.models.functions import Round
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView, UpdateView

from bookings.models import Booking
from items.models import Item
from rently.utils import DataMixin
from users.models import RenterAccountLink, User

from .forms import BookingFilterForm, BookingForm


class BookingListView(DataMixin, ListView):
    title_page = "Список бронирований"
    model = Booking
    template_name = "bookings/booking_list.html"
    context_object_name = "bookings"
    allow_empty = True
    extra_context = {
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


class BookingDetailView(DataMixin, BookingNotFoundMixin, DetailView):
    model = Booking
    template_name = "bookings/booking_detail.html"
    context_object_name = "booking"
    pk_url_kwarg = "booking_id"

    def get_queryset(self):
        return Booking.objects.select_related("item", "user")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        return self.get_mixin_context(
            context,
            title=f"Бронирование №{self.object.pk}",
        )


class BookingFormViewMixin:
    model = Booking
    form_class = BookingForm
    template_name = "bookings/booking_form.html"
    context_object_name = "booking"
    success_url = reverse_lazy("bookings:bookings")

    def form_valid(self, form):
        overlapping = Booking.objects.active().filter(
            item=form.cleaned_data["item"],
            start_date__lte=form.cleaned_data["end_date"],
            end_date__gte=form.cleaned_data["start_date"],
        )

        if self.object is not None:
            overlapping = overlapping.exclude(pk=self.object.pk)

        if overlapping.exists():
            form.add_error(None, "Вещь уже забронирована на выбранный период.")
            return self.form_invalid(form)

        return super().form_valid(form)


class BookingCreateView(DataMixin, BookingFormViewMixin, CreateView):
    title_page = "Создание бронирования"

    def get_initial(self):
        initial = super().get_initial()
        today = timezone.localdate()
        initial.update(start_date=today, end_date=today)
        return initial

    def form_valid(self, form):
        auth_user = self.request.user
        if not auth_user.is_authenticated:
            form.add_error(None, "Войдите в систему, чтобы создать бронирование.")
            return self.form_invalid(form)

        link = (
            RenterAccountLink.objects.select_related("renter")
            .filter(account=self.request.user)
            .first()
        )

        if link is None:
            form.add_error(None, "Для этой учётной записи не настроен арендатор.")
            return self.form_invalid(form)

        form.instance.user = link.renter
        return super().form_valid(form)


class BookingUpdateView(
    DataMixin, BookingNotFoundMixin, BookingFormViewMixin, UpdateView
):
    title_page = "Редактирование бронирования"
    pk_url_kwarg = "booking_id"

    def get_queryset(self):
        return Booking.objects.active()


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
