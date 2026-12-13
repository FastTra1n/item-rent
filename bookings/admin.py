from django.contrib import admin, messages

from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "item",
        "item_price",
        "user",
        "start_date",
        "end_date",
        "status",
    )
    list_display_links = ("id",)
    search_fields = ("item__name", "user__name")
    list_filter = ("status", "start_date")
    ordering = ("-start_date", "-pk")
    list_per_page = 20
    readonly_fields = ("id",)

    list_select_related = ("item", "user")
    date_hierarchy = "start_date"
    autocomplete_fields = ("item", "user")
    actions = ("cancel_bookings", "restore_bookings")

    def has_cancel_permission(self, request):
        return request.user.has_perm("bookings.cancel_booking")

    @admin.display(
        description="Цена аренды",
        ordering="item__price",
    )
    def item_price(self, obj):
        return obj.item.price

    @admin.action(permissions=["cancel"], description="Отменить выбранные бронирования")
    def cancel_bookings(self, request, queryset):
        count = queryset.filter(status=Booking.Status.ACTIVE).update(
            status=Booking.Status.CANCELLED,
        )
        self.message_user(request, f"Отменено бронирований: {count}.")

    @admin.action(permissions=["change"], description="Вернуть в активные")
    def restore_bookings(self, request, queryset):
        count = queryset.update(status=Booking.Status.ACTIVE)

        self.message_user(
            request,
            f"Возвращено бронирований: {count}.",
            messages.SUCCESS,
        )
