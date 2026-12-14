from django.contrib.auth import SESSION_KEY
from django.core.exceptions import NON_FIELD_ERRORS
from django.urls import reverse
from pytest_django.asserts import assertRedirects


def test_login_page_opens(client, db):
    response = client.get(reverse("users:login"))

    assert response.status_code == 200
    assert "username" in response.context["form"].fields


def test_user_can_register(client, db, django_user_model, user_password):
    response = client.post(
        reverse("users:register"),
        {
            "username": "new_renter",
            "name": "Тестовый арендатор",
            "email": "new-renter@example.com",
            "phone": "1234567892",
            "password1": user_password,
            "password2": user_password,
        },
    )

    assertRedirects(
        response, reverse("users:register_done"), fetch_redirect_response=False
    )
    created = django_user_model.objects.get(username="new_renter")
    assert created.email == "new-renter@example.com"
    assert created.check_password(user_password)


def test_user_can_login(client, user, user_password):
    response = client.post(
        reverse("users:login"),
        {
            "username": user.username,
            "password": user_password,
        },
    )

    assertRedirects(response, reverse("homepage:index"), fetch_redirect_response=False)
    assert client.session[SESSION_KEY] == str(user.pk)


def test_wrong_password_keeps_user_logged_out(client, user):
    response = client.post(
        reverse("users:login"),
        {
            "username": user.username,
            "password": "Wrong!Fixture-J85",
        },
    )

    assert response.status_code == 200
    assert response.context["form"].has_error(NON_FIELD_ERRORS, "invalid_login")
    assert SESSION_KEY not in client.session


def test_user_can_logout(authenticated_client):
    response = authenticated_client.post(reverse("users:logout"))

    assertRedirects(response, reverse("homepage:index"), fetch_redirect_response=False)
    assert SESSION_KEY not in authenticated_client.session


def test_profile_uses_current_user(authenticated_client, user):
    response = authenticated_client.get(reverse("users:profile"))

    assert response.status_code == 200
    assert response.context["form"].instance == user


def test_user_can_edit_own_profile(authenticated_client, user):
    original_username = user.username
    url = reverse("users:profile")
    response = authenticated_client.post(
        url,
        {
            "name": "Анна Соколова",
            "email": "anna-new@example.com",
            "username": "another_username",
        },
    )

    assertRedirects(response, url, fetch_redirect_response=False)
    user.refresh_from_db()
    assert user.name == "Анна Соколова"
    assert user.email == "anna-new@example.com"
    assert user.username == original_username


def test_guest_cannot_open_profile(client, db):
    url = reverse("users:profile")

    response = client.get(url)

    assertRedirects(
        response, f"{reverse('users:login')}?next={url}", fetch_redirect_response=False
    )
