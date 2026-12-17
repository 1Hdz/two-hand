# -*- coding: utf-8 -*-
"""后台用户管理：列表、封禁、解封。"""
from django.conf import settings
from django.shortcuts import render

from app01.models import OperationLog, ProfileStatus
from app01.utils.helpers import get_or_create_profile, log_operation, paginate
from app01.utils.response import fail, ok
from django.contrib.auth.models import User


def user_admin_list(request):
    if not request.user.is_staff:
        return fail("无权访问后台")
    queryset = User.objects.select_related("profile").all().order_by("id")
    if request.GET.get("keyword"):
        queryset = queryset.filter(
            username__icontains=request.GET["keyword"]
        )
    page = paginate(
        queryset, request.GET.get("page", 1), settings.PAGE_SIZE
    )
    return render(request, "app01/user_admin.html", {
        "page": page, "filters": request.GET,
    })


def user_ban(request):
    if not request.user.is_staff:
        return fail("无权封禁用户")
    user = User.objects.filter(id=request.POST.get("id")).first()
    if user is None:
        return fail("用户不存在")
    if user.id == request.user.id:
        return fail("不能封禁当前登录账号")
    profile = get_or_create_profile(user)
    profile.status = ProfileStatus.BANNED
    profile.save(update_fields=["status"])
    log_operation(request.user, "封禁用户", user.username)
    return ok()


def user_unban(request):
    if not request.user.is_staff:
        return fail("无权解封用户")
    user = User.objects.filter(id=request.POST.get("id")).first()
    if user is None:
        return fail("用户不存在")
    profile = get_or_create_profile(user)
    profile.status = ProfileStatus.NORMAL
    profile.save(update_fields=["status"])
    log_operation(request.user, "解封用户", user.username)
    return ok()


def log_list(request):
    """操作日志（只读，管理员）。"""
    if not request.user.is_staff:
        return fail("无权访问后台")
    queryset = OperationLog.objects.select_related("operator").all()
    if request.GET.get("keyword"):
        queryset = queryset.filter(
            action__icontains=request.GET["keyword"]
        )
    page = paginate(
        queryset, request.GET.get("page", 1), settings.PAGE_SIZE
    )
    return render(request, "app01/log_list.html", {"page": page})
