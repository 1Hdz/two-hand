# -*- coding: utf-8 -*-
"""通用辅助：用户档案、操作日志、分页。"""
from django.core.paginator import Paginator

from app01.models import UserProfile, OperationLog


def get_or_create_profile(user):
    """获取用户档案，不存在则自动创建。"""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def log_operation(user, action, target="", detail=""):
    """记录一条操作日志。"""
    OperationLog.objects.create(
        operator=user, action=action, target=target, detail=detail
    )


def paginate(queryset, page_no, per_page):
    """对查询集分页，返回当前页对象。"""
    return Paginator(queryset, per_page).get_page(page_no)
