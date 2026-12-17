# -*- coding: utf-8 -*-
"""登录拦截与封禁兜底中间件。"""
from django.conf import settings
from django.contrib.auth import logout
from django.shortcuts import redirect

from app01.utils.helpers import get_or_create_profile


class LoginRequiredMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        whitelisted = any(
            path.startswith(entry) for entry in settings.LOGIN_WHITE_LIST
        )

        if not request.user.is_authenticated:
            if not whitelisted:
                return redirect("/login/")
        else:
            # 已封禁用户：强制退出，除注销外不允许任何操作
            profile = get_or_create_profile(request.user)
            if profile.is_banned and not path.startswith("/logout"):
                logout(request)
                return redirect("/login/")

        return self.get_response(request)
