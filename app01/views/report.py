# -*- coding: utf-8 -*-
"""举报：提交、后台审核与联动处置。"""
import datetime as dt

from django.conf import settings
from django.db import transaction
from django.shortcuts import render

from app01.models import (
    LostFoundItem, Order, Product, ProfileStatus, Report, ReportStatus,
    TargetType, User,
)
from app01.utils.helpers import log_operation, paginate
from app01.utils.response import fail, ok


def report_list(request):
    if not request.user.is_staff:
        return fail("无权访问后台")
    queryset = Report.objects.select_related(
        "reporter", "handler"
    )
    if request.GET.get("status"):
        queryset = queryset.filter(status=request.GET["status"])
    if request.GET.get("target_type"):
        queryset = queryset.filter(target_type=request.GET["target_type"])
    page = paginate(
        queryset, request.GET.get("page", 1), settings.PAGE_SIZE
    )
    return render(request, "app01/report_list.html", {
        "page": page, "filters": request.GET,
    })


@transaction.atomic
def report_submit(request):
    target_type = request.POST.get("target_type")
    report_type = request.POST.get("report_type", "").strip()
    description = request.POST.get("description", "").strip()

    if target_type not in TargetType.values:
        return fail("举报对象类型无效")
    if not report_type or not description:
        return fail("请填写举报类型和说明")

    item = product = target_user = None
    if target_type == TargetType.ITEM:
        item = LostFoundItem.objects.filter(
            id=request.POST.get("target_id")
        ).first()
        if item is None:
            return fail("被举报信息不存在")
        if item.reports.filter(status=ReportStatus.PENDING).exists():
            return fail("该信息已有待处理举报，请勿重复提交")
    elif target_type == TargetType.PRODUCT:
        product = Product.objects.filter(
            id=request.POST.get("target_id")
        ).first()
        if product is None:
            return fail("被举报商品不存在")
        if product.reports.filter(status=ReportStatus.PENDING).exists():
            return fail("该商品已有待处理举报，请勿重复提交")
    else:
        target_user = User.objects.filter(
            id=request.POST.get("target_id")
        ).first()
        if target_user is None:
            return fail("被举报用户不存在")
        if target_user.user_reports.filter(
            status=ReportStatus.PENDING
        ).exists():
            return fail("该用户已有待处理举报，请勿重复提交")

    report = Report.objects.create(
        reporter=request.user, target_type=target_type,
        item=item, product=product, target_user=target_user,
        report_type=report_type, description=description,
    )
    log_operation(request.user, "提交举报", report_type)
    return ok({"id": report.id})


@transaction.atomic
def report_handle(request):
    if not request.user.is_staff:
        return fail("无权审核举报")
    report = Report.objects.select_for_update().filter(
        id=request.POST.get("report_id")
    ).first()
    if report is None:
        return fail("举报不存在")
    if report.status != ReportStatus.PENDING:
        return fail("该举报已处理")

    action = request.POST.get("action")
    note = request.POST.get("note", "")
    report.handler = request.user
    report.handle_note = note
    report.handled_at = dt.datetime.now()

    if action == "reject":
        report.status = ReportStatus.REJECTED
        report.save()
        log_operation(request.user, "驳回举报", str(report.id))
        return ok()

    report.status = ReportStatus.HANDLED
    report.save()

    # 联动处置：下架信息/商品或封禁用户
    if request.POST.get("do_action") == "1":
        if report.target_type == TargetType.ITEM and report.item:
            report.item.status = "closed"
            report.item.save(update_fields=["status"])
        elif report.target_type == TargetType.PRODUCT and report.product:
            report.product.status = "off_shelf"
            report.product.save(update_fields=["status"])
        elif report.target_type == TargetType.USER and report.target_user:
            profile = report.target_user.profile
            profile.status = ProfileStatus.BANNED
            profile.save(update_fields=["status"])

    log_operation(request.user, "审核通过举报", str(report.id))
    return ok()
