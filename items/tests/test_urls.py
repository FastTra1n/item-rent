from django.urls import reverse


def test_item_urls():
    assert reverse("items:list") == "/items/"
    assert reverse("items:detail", kwargs={"slug": "drill-1"}) == "/items/drill-1/"