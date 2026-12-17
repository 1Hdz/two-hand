# -*- coding: utf-8 -*-
"""个人中心：资料维护与我的发布/申请/举报。"""
from django.shortcuts import render

from app01.utils.helpers import get_or_create_profile, log_operation
from app01.utils.response import ok


def profile_view(request):
    profile = get_or_create_profile(request.user)

    if request.method == "POST":
        profile.student_no = request.POST.get("student_no", "").strip()
        profile.campus = request.POST.get("campus", "").strip()
        profile.phone = request.POST.get("phone", "").strip()
        if request.FILES.get("avatar"):
            profile.avatar = request.FILES["avatar"]
        profile.save()
        log_operation(request.user, "更新个人资料", request.user.username)
        return ok()

    return render(request, "app01/profile.html", {
        "profile": profile,
        "my_items": request.user.items.all()[:8],
        "my_claims": request.user.claims.select_related("item").all()[:8],
        "my_reports": request.user.reports.all()[:8],
    })
