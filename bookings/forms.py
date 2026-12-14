from django import forms
from django.utils import timezone

from items.models import Item
from users.models import User

from .models import Booking


class BookingFilterForm(forms.Form):
    date = forms.DateField(
        required=False,
        label="Дата аренды",
        widget=forms.DateInput(
            format="%Y-%m-%d",
            attrs={
                "type": "date",
                "class": "form-control",
            },
        ),
    )

    item = forms.ModelChoiceField(
        queryset=Item.objects.order_by("name", "pk"),
        required=False,
        label="Вещь",
        empty_label="Все вещи",
        widget=forms.Select(
            attrs={"class": "form-select"},
        ),
    )

    sort = forms.ChoiceField(
        required=False,
        label="Сортировка",
        choices=[
            ("date", "По дате начала"),
            ("date_desc", "По дате начала: сначала новые"),
            ("item", "По вещи"),
        ],
        widget=forms.Select(
            attrs={"class": "form-select"},
        ),
    )


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking

        fields = [
            "item",
            "start_date",
            "end_date",
        ]

        labels = {
            "item": "Вещь",
            "start_date": "Начало аренды",
            "end_date": "Окончание аренды",
        }

        help_texts = {
            "start_date": "Сегодняшняя или будущая дата.",
            "end_date": "Последний день аренды включается в период.",
        }

        widgets = {
            "item": forms.Select(
                attrs={"class": "form-select"},
            ),
            "start_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "type": "date",
                    "class": "form-control",
                },
            ),
            "end_date": forms.DateInput(
                format="%Y-%m-%d",
                attrs={
                    "type": "date",
                    "class": "form-control",
                },
            ),
        }

    def clean_start_date(self):
        start_date = self.cleaned_data["start_date"]

        if start_date < timezone.localdate():
            raise forms.ValidationError("Нельзя начать аренду в прошлом.")

        return start_date

    def clean(self):
        cleaned_data = super().clean()
        item = cleaned_data.get("item")
        start = cleaned_data.get("start_date")
        end = cleaned_data.get("end_date")
    
        if item is None or start is None or end is None or end < start:
            return cleaned_data
    
        overlapping = Booking.objects.active().filter(
            item=item,
            start_date__lte=end,
            end_date__gte=start,
        )
    
        if self.instance.pk is not None:
            overlapping = overlapping.exclude(pk=self.instance.pk)
    
        if overlapping.exists():
            raise forms.ValidationError(
                "Вещь уже забронирована на выбранный период.",
                code="overlap",
            )
    
        return cleaned_data
