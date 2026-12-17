# -*- coding: utf-8 -*-
"""二手商品：列表、详情、保存、删除、下架。"""
from django.conf import settings
from django.shortcuts import render

from app01.forms import ProductForm
from app01.models import Category, CategoryScope, Product
from app01.utils.helpers import log_operation, paginate
from app01.utils.response import fail, form_errors, ok

CAMPUS_CHOICES = ["主校区", "东校区", "西校区"]


def _filter_products(params):
    queryset = Product.objects.select_related("category", "seller")
    if params.get("category"):
        queryset = queryset.filter(category_id=params["category"])
    if params.get("campus"):
        queryset = queryset.filter(campus=params["campus"])
    if params.get("condition"):
        queryset = queryset.filter(condition=params["condition"])
    if params.get("keyword"):
        queryset = queryset.filter(title__icontains=params["keyword"])
    if params.get("min"):
        queryset = queryset.filter(price__gte=params["min"])
    if params.get("max"):
        queryset = queryset.filter(price__lte=params["max"])
    return queryset


def product_list(request):
    page = paginate(
        _filter_products(request.GET),
        request.GET.get("page", 1), settings.PAGE_SIZE,
    )
    return render(request, "app01/product_list.html", {
        "page": page,
        "categories": Category.objects.filter(scope=CategoryScope.PRODUCT),
        "campus_choices": CAMPUS_CHOICES,
        "filters": request.GET,
    })


def product_table(request):
    page = paginate(
        _filter_products(request.GET),
        request.GET.get("page", 1), settings.PAGE_SIZE,
    )
    return render(request, "app01/part/product_table.html", {"page": page})


def product_detail(request):
    product = Product.objects.select_related(
        "category", "seller"
    ).filter(id=request.GET.get("id")).first()
    if product is None:
        return fail("商品不存在")
    return render(request, "app01/product_detail.html", {"product": product})


def product_save(request):
    if request.method == "GET":
        instance = Product.objects.filter(
            id=request.GET.get("id")
        ).first()
        if instance and instance.seller_id != request.user.id \
                and not request.user.is_staff:
            return fail("无权编辑他人商品")
        return render(request, "app01/product_form.html", {
            "form": ProductForm(instance=instance),
        })

    instance = None
    if request.POST.get("id"):
        instance = Product.objects.filter(id=request.POST["id"]).first()
        if instance and instance.seller_id != request.user.id \
                and not request.user.is_staff:
            return fail("无权编辑他人商品")

    form = ProductForm(request.POST, request.FILES, instance=instance)
    if not form.is_valid():
        return form_errors(form)

    product = form.save(commit=False)
    if instance is None:
        product.seller = request.user
    product.save()
    log_operation(request.user, "发布二手商品", product.title)
    return ok({"id": product.id})


def product_delete(request):
    product = Product.objects.filter(id=request.POST.get("id")).first()
    if product is None:
        return fail("商品不存在")
    if product.seller_id != request.user.id and not request.user.is_staff:
        return fail("无权删除他人商品")
    title = product.title
    product.delete()
    log_operation(request.user, "删除二手商品", title)
    return ok()


def product_off_shelf(request):
    product = Product.objects.filter(id=request.POST.get("id")).first()
    if product is None:
        return fail("商品不存在")
    if product.seller_id != request.user.id and not request.user.is_staff:
        return fail("无权下架他人商品")
    product.status = "off_shelf"
    product.save(update_fields=["status"])
    log_operation(request.user, "下架二手商品", product.title)
    return ok()
