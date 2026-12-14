def test_user_creation_and_hashed_password(user, user_password):
    user.refresh_from_db()

    assert user.username == "renter_a"
    assert user.name == "Анна"
    assert user.email == "renter-a@example.com"
    assert user.phone == "1234567890"
    assert user.password != user_password
    assert user.check_password(user_password)
    assert user.name in str(user)
