import pytest
from django.urls import reverse


@pytest.mark.parametrize(
    ("name", "path"),
    [
        ("register", "/users/register/"),
        ("login", "/users/login/"),
        ("logout", "/users/logout/"),
        ("profile", "/users/profile/"),
    ],
)
def test_user_url(name, path):
    assert reverse(f"users:{name}") == path
