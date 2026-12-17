# -*- coding: utf-8 -*-
"""失物招领信息：列表、详情、保存、删除、关闭。"""
from django.conf import settings
from django.shortcuts import render

from app01.forms import ItemForm
from app01.models import Category, CategoryScope, LostFoundItem
from app01.utils.helpers import log_operation, paginate
from app01.utils.response import fail, form_errors, ok

CAMPUS_CHOICES = ["主校区", "东校区", "西校区"]


def _filter_items(params):
    queryset = LostFoundItem.objects.select_related("category", "publisher")
    if params.get("kind"):
        queryset = queryset.filter(kind=params["kind"])
    if params.get("category"):
        queryset = queryset.filter(category_id=params["category"])
    if params.get("campus"):
        queryset = queryset.filter(campus=params["campus"])
    if params.get("keyword"):
        queryset = queryset.filter(title__icontains=params["keyword"])
    if params.get("date"):
        queryset = queryset.filter(happen_time__date=params["date"])
    return queryset


def item_list(request):
    page = paginate(
        _filter_items(request.GET),
        request.GET.get("page", 1), settings.PAGE_SIZE,
    )
    return render(request, "app01/item_list.html", {
        "page": page,
        "categories": Category.objects.filter(scope=CategoryScope.ITEM),
        "campus_choices": CAMPUS_CHOICES,
        "filters": request.GET,
    })


def item_table(request):
    page = paginate(
        _filter_items(request.GET),
        request.GET.get("page", 1), settings.PAGE_SIZE,
    )
    return render(request, "app01/part/item_table.html", {"page": page})


def item_detail(request):
    item = LostFoundItem.objects.select_related(
        "category", "publisher"
    ).filter(id=request.GET.get("id")).first()
    if item is None:
        return fail("信息不存在")
    claims = item.claims.select_related("applicant").all()
    return render(request, "app01/item_detail.html", {
        "item": item, "claims": claims,
    })


def item_save(request):
    if request.method == "GET":
        instance = LostFoundItem.objects.filter(
            id=request.GET.get("id")
        ).first()
        if instance and instance.publisher_id != request.user.id \
                and not request.user.is_staff:
            return fail("无权编辑他人信息")
        return render(request, "app01/item_form.html", {
            "form": ItemForm(instance=instance),
        })

    instance = None
    if request.POST.get("id"):
        instance = LostFoundItem.objects.filter(
            id=request.POST["id"]
        ).first()
        if instance and instance.publisher_id != request.user.id \
                and not request.user.is_staff:
            return fail("无权编辑他人信息")

    form = ItemForm(request.POST, request.FILES, instance=instance)
    if not form.is_valid():
        return form_errors(form)

    item = form.save(commit=False)
    if instance is None:
        item.publisher = request.user
    item.save()
    log_operation(request.user, "发布失物信息", item.title)
    return ok({"id": item.id})


def item_delete(request):
    item = LostFoundItem.objects.filter(id=request.POST.get("id")).first()
    if item is None:
        return fail("信息不存在")
    if item.publisher_id != request.user.id and not request.user.is_staff:
        return fail("无权删除他人信息")
    title = item.title
    item.delete()
    log_operation(request.user, "删除失物信息", title)
    return ok()


def item_close(request):
    item = LostFoundItem.objects.filter(id=request.POST.get("id")).first()
    if item is None:
        return fail("信息不存在")
    if item.publisher_id != request.user.id and not request.user.is_staff:
        return fail("无权关闭他人信息")
    item.status = "closed"
    item.save(update_fields=["status"])
    log_operation(request.user, "关闭失物信息", item.title)
    return ok()
