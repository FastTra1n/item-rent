from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from bookings.models import Booking

from .models import User


class UserBookingInline(admin.TabularInline):
    model = Booking
    fk_name = "user"
    fields = ("item", "start_date", "end_date", "status")
    extra = 0
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = (
        "id",
        "username",
        "name",
        "phone",
        "rating",
        "email",
        "is_staff",
        "is_active",
    )
    list_display_links = ("name",)
    search_fields = ("name", "phone", "username", "email")
    ordering = ("name", "pk")
    list_per_page = 20
    readonly_fields = ("id",)
    inlines = (UserBookingInline,)

    fieldsets = DjangoUserAdmin.fieldsets + (
        (
            "Личная информация",
            {
                "fields": (
                    "name",
                    "phone",
                )
            },
        ),
        ("Дополнительная информация", {"fields": ("id", "rating",)}),
    )

    add_fieldsets = DjangoUserAdmin.add_fieldsets + (
        ("Учётная запись", {"fields": ("name", "phone", "email")}),
    )
