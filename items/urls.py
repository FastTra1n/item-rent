from django.urls import path

from . import views

app_name = "items"

urlpatterns = [
    path("", views.items_list, name="list"),
    path("available/", views.available_items, name="available"),
    path("create/", views.item_create, name="item_create"),
    path("<slug:slug>/", views.ItemDetailView.as_view(), name="detail"),
]
