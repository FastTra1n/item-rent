from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

from .forms import LoginForm
from .views import ProfileUpdateView, RegisterView

app_name = "users"

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            authentication_form=LoginForm,
            template_name="registration/form_page.html",
            extra_context={
                "title": "Вход",
                "submit_label": "Войти",
                "show_login_links": True,
            },
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("register/", RegisterView.as_view(), name="register"),
    path(
        "register-done/",
        TemplateView.as_view(
            template_name="registration/status.html",
            extra_context={
                "title": "Регистрация завершена",
                "message": "Учётная запись создана. Теперь можно войти.",
            },
        ),
        name="register_done",
    ),
    path("profile/", ProfileUpdateView.as_view(), name="profile"),
    path(
        "password-change/",
        auth_views.PasswordChangeView.as_view(
            template_name="registration/form_page.html",
            success_url=reverse_lazy("users:password_change_done"),
            extra_context={"title": "Смена пароля", "submit_label": "Сменить пароль"},
        ),
        name="password_change",
    ),
    path(
        "password-change/done/",
        auth_views.PasswordChangeDoneView.as_view(
            template_name="registration/status.html",
            extra_context={"title": "Пароль изменён", "link_to_profile": True},
        ),
        name="password_change_done",
    ),
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="registration/form_page.html",
            email_template_name="registration/password_reset_email.html",
            subject_template_name="registration/password_reset_subject.txt",
            success_url=reverse_lazy("users:password_reset_done"),
            extra_context={
                "title": "Восстановление пароля",
                "submit_label": "Получить ссылку",
            },
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="registration/status.html",
            extra_context={
                "title": "Запрос принят",
                "message": "Если для этого адреса доступно восстановление, "
                "будет подготовлено письмо со ссылкой.",
            },
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="registration/status.html",
            extra_context={"title": "Новый пароль установлен"},
        ),
        name="password_reset_complete",
    ),
    path(
        "password-reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="registration/form_page.html",
            success_url=reverse_lazy("users:password_reset_complete"),
            extra_context={
                "title": "Установка нового пароля",
                "submit_label": "Установить пароль",
                "reset_confirm": True,
            },
        ),
        name="password_reset_confirm",
    ),
]
