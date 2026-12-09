import re
from datetime import UTC, datetime

from django.http import Http404
from django.shortcuts import redirect, render
from django.views.generic import DetailView

from bookings.models import Booking
from items.models import Item
from rently.utils import DataMixin

from .forms import ItemForm


def items_list(request):
    q = request.GET.get("q", "").strip()[:200]
    items = Item.objects.all().order_by("name")
    if q:
        items = items.filter(name__iregex=re.escape(q))

    context = {"items": items, "q": q}

    return render(request, "items/item_list.html", context)


class ItemDetailView(DataMixin, DetailView):
    model = Item
    template_name = "items/item_detail.html"
    context_object_name = "item"
    slug_field = "slug"
    slug_url_kwarg = "slug"

    def get_queryset(self):
        return Item.objects.select_related("owner")

    def get(self, request, *args, **kwargs):
        try:
            return super().get(request, *args, **kwargs)
        except Http404:
            return render(
                request,
                self.template_name,
                {"item": None},
                status=404,
            )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = datetime.now(tz=UTC).date().isoformat()
        is_occupied = self.object.bookings.active().for_date(today).exists()

        return self.get_mixin_context(
            context,
            title=f"Вещь – {self.object.name}",
            status="забронировано" if is_occupied else "доступно",
            badge="bg-danger" if is_occupied else "bg-success",
        )


def available_items(request):
    start_date = request.GET.get("start_date", "").strip()
    end_date = request.GET.get("end_date", "").strip()

    items_list = []
    error = None

    if start_date or end_date:
        if not start_date or not end_date:
            error = "Укажите дату начала и дату окончания."
        else:
            try:
                start = (
                    datetime.strptime(
                        start_date,
                        "%Y-%m-%d",
                    )
                    .date()
                    .isoformat()
                )
                end = (
                    datetime.strptime(
                        end_date,
                        "%Y-%m-%d",
                    )
                    .date()
                    .isoformat()
                )
            except ValueError:
                error = "Укажите корректную дату."
            else:
                booked_item_ids = (
                    Booking.objects.active()
                    .filter(
                        start_date__lte=end,
                        end_date__gte=start,
                    )
                    .values_list("item_id", flat=True)
                )

                items_list = Item.objects.exclude(
                    pk__in=booked_item_ids,
                ).order_by("name", "pk")

    context = {
        "items": items_list,
        "start_date": start_date,
        "end_date": end_date,
        "error": error,
    }

    return render(request, "items/available.html", context)


def item_create(request):
    if request.method == "POST":
        form = ItemForm(
            request.POST,
            request.FILES,
        )

        if form.is_valid():
            item = form.save()
            return redirect(item.get_absolute_url())
    else:
        form = ItemForm()

    return render(
        request,
        "items/item_form.html",
        {"form": form},
    )
