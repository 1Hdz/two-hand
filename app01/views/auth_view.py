# -*- coding: utf-8 -*-
"""登录、验证码、注销。"""
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse
from django.shortcuts import redirect, render

from app01.utils.captcha import create_captcha
from app01.utils.helpers import get_or_create_profile


def captcha_image(request):
    """返回验证码图片，并把答案写入 session。"""
    image_bytes = create_captcha(request)
    return HttpResponse(image_bytes, content_type="image/png")


def login_view(request):
    if request.method == "GET":
        return render(request, "app01/login.html")

    username = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")
    captcha = request.POST.get("captcha", "").strip().upper()
    session_code = request.session.get("captcha", "").upper()

    if not session_code or captcha != session_code:
        return render(request, "app01/login.html", {"error": "验证码错误"})

    user = authenticate(request, username=username, password=password)
    if user is None:
        return render(request, "app01/login.html", {"error": "用户名或密码错误"})

    profile = get_or_create_profile(user)
    if profile.is_banned:
        return render(request, "app01/login.html", {"error": "该账号已被封禁，请联系管理员"})

    login(request, user)
    return redirect("/")


def logout_view(request):
    logout(request)
    return redirect("/login/")
