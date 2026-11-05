from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    UserChangeForm,
    UserCreationForm,
)

from books.forms import BootstrapFormMixin
from books.models import Category

PROFILE_FIELDS = (
    'email',
    'last_name',
    'first_name',
    'gender',
    'age',
    'weekly_avg_reading_time',
    'annual_reading_amount',
    'profile_image',
    'interested_categories',
)


class CustomUserCreationForm(BootstrapFormMixin, UserCreationForm):
    """F603: 회원가입용 Form (Django 제공 UserCreationForm 확장)."""

    interested_categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='관심 장르',
    )

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ('username',) + PROFILE_FIELDS


class CustomUserChangeForm(BootstrapFormMixin, UserChangeForm):
    """F603: 회원정보 수정용 Form.

    일반 사용자가 수정하면 안 되는 필드(is_staff, is_superuser, groups 등)는 제외한다.
    비밀번호는 별도의 change_password 페이지에서 변경하므로 기본 password 필드도 제거한다.
    """

    password = None

    interested_categories = forms.ModelMultipleChoiceField(
        queryset=Category.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
        label='관심 장르',
    )

    class Meta(UserChangeForm.Meta):
        model = get_user_model()
        fields = ('username',) + PROFILE_FIELDS


class CustomAuthenticationForm(BootstrapFormMixin, AuthenticationForm):
    """F607: 로그인 Form (Django 제공 AuthenticationForm 사용)"""


class CustomPasswordChangeForm(BootstrapFormMixin, PasswordChangeForm):
    """F614: 비밀번호 변경 Form (Django 제공 PasswordChangeForm 사용)"""
