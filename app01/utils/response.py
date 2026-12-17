# -*- coding: utf-8 -*-
"""统一 Ajax JSON 响应。"""
from django.http import JsonResponse


def ok(data=None):
    """业务成功。"""
    return JsonResponse({"status": True, "data": data or {}})


def fail(error, data=None):
    """业务失败，HTTP 仍为 200。"""
    payload = {"status": False, "error": error}
    if data is not None:
        payload["data"] = data
    return JsonResponse(payload)


def form_errors(form):
    """表单字段级错误。"""
    return JsonResponse({"status": False, "errors": form.errors})
