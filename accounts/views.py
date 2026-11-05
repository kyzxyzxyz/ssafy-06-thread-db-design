from django.contrib.auth import get_user_model
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from .forms import (
    CustomAuthenticationForm,
    CustomPasswordChangeForm,
    CustomUserChangeForm,
    CustomUserCreationForm,
)


@require_http_methods(['GET', 'POST'])
def login(request):
    """F607: 로그인"""
    if request.user.is_authenticated:
        return redirect('books:index')

    if request.method == 'POST':
        form = CustomAuthenticationForm(request, request.POST)
        if form.is_valid():
            auth_login(request, form.get_user())
            next_url = request.GET.get('next')
            if next_url and url_has_allowed_host_and_scheme(
                next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(next_url)
            return redirect('books:index')
    else:
        form = CustomAuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})


@require_POST
def logout(request):
    """F608: 로그아웃"""
    if request.user.is_authenticated:
        auth_logout(request)
    return redirect('books:index')


@require_http_methods(['GET', 'POST'])
def signup(request):
    """F609: 회원가입 후 자동 로그인"""
    if request.user.is_authenticated:
        return redirect('books:index')

    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('books:index')
    else:
        form = CustomUserCreationForm()
    return render(request, 'accounts/signup.html', {'form': form})


@require_safe
def profile(request, username):
    """F610: 사용자 프로필 (로그인 여부와 무관)"""
    person = get_object_or_404(get_user_model(), username=username)
    context = {
        'person': person,
        'threads': person.thread_set.select_related('book').order_by('-created_at'),
        'is_following': (
            request.user.is_authenticated
            and person.followers.filter(pk=request.user.pk).exists()
        ),
    }
    return render(request, 'accounts/profile.html', context)


@require_POST
def follow(request, user_pk):
    """F611: 팔로우 / 언팔로우 토글"""
    if not request.user.is_authenticated:
        return redirect('accounts:login')

    person = get_object_or_404(get_user_model(), pk=user_pk)
    if person != request.user:
        if person.followers.filter(pk=request.user.pk).exists():
            person.followers.remove(request.user)
        else:
            person.followers.add(request.user)
    return redirect('accounts:profile', person.username)


@login_required
@require_http_methods(['GET', 'POST'])
def update(request):
    """F612: 회원정보 수정"""
    if request.method == 'POST':
        form = CustomUserChangeForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            return redirect('books:index')
    else:
        form = CustomUserChangeForm(instance=request.user)
    return render(request, 'accounts/update.html', {'form': form})


@require_POST
def delete(request):
    """F613: 회원탈퇴"""
    if request.user.is_authenticated:
        request.user.delete()
        auth_logout(request)
    return redirect('books:index')


@login_required
@require_http_methods(['GET', 'POST'])
def change_password(request):
    """F614: 비밀번호 변경 (변경 후에도 로그인 유지)"""
    if request.method == 'POST':
        form = CustomPasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)
            return redirect('books:index')
    else:
        form = CustomPasswordChangeForm(request.user)
    return render(request, 'accounts/change_password.html', {'form': form})
