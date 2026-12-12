from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import CreateView, UpdateView

from .forms import CustomUserCreationForm, UserProfileForm


class RegisterView(CreateView):
    form_class = CustomUserCreationForm
    template_name = "registration/form_page.html"
    success_url = reverse_lazy("users:register_done")
    extra_context = {"title": "Регистрация", "submit_label": "Зарегистрироваться"}


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    form_class = UserProfileForm
    template_name = "registration/form_page.html"
    success_url = reverse_lazy("users:profile")
    extra_context = {
        "title": "Мой профиль",
        "submit_label": "Сохранить",
        "show_profile": True,
    }

    def get_object(self, queryset=None):
        return self.request.user
