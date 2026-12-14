from django.urls import reverse


def test_homepage_opens(client, db):
    response = client.get(reverse("homepage:index"))

    assert response.status_code == 200
    assert "homepage/index.html" in {template.name for template in response.templates}
