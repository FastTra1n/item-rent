from users.forms import CustomUserCreationForm


def registration_data(user_password, username="new_renter"):
    return {
        "username": username,
        "name": "Тестовый арендатор",
        "email": "new-renter@example.com",
        "phone": "1234567892",
        "password1": user_password,
        "password2": user_password,
    }


def test_registration_form_accepts_valid_data(db, user_password):
    form = CustomUserCreationForm(data=registration_data(user_password))

    assert form.is_valid(), form.errors


def test_registration_form_rejects_mismatched_passwords(db, user_password):
    data = registration_data(user_password)
    data["password2"] = "Different!Password9"
    form = CustomUserCreationForm(data=data)

    assert not form.is_valid()
    assert "password2" in form.errors


def test_registration_form_rejects_duplicate_username(user, user_password):
    form = CustomUserCreationForm(data=registration_data(user_password, user.username))

    assert not form.is_valid()
    assert "username" in form.errors
