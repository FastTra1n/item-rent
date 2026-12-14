from django.urls import reverse


def test_guest_can_open_catalog(client, item):
    response = client.get(reverse("items:list"))

    assert response.status_code == 200
    assert item in response.context["items"]


def test_guest_can_open_item_detail(client, item):
    response = client.get(item.get_absolute_url())

    assert response.status_code == 200
    assert response.context["item"] == item