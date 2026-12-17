# -*- coding: utf-8 -*-
"""数据看板：指标卡 + ECharts 数据，全部来自数据库聚合。"""
import datetime as dt

from django.db.models import Count, Sum
from django.shortcuts import render

from app01.models import (
    ClaimApplication, ClaimStatus, ItemKind, ItemStatus, LostFoundItem,
    Order, OrderStatus, Product, ProductStatus, Report, ReportStatus,
)


def dashboard(request):
    today = dt.date.today()
    day_start = dt.datetime.combine(today, dt.time.min)
    day_end = dt.datetime.combine(today, dt.time.max)

    # ===== 指标 =====
    item_total = LostFoundItem.objects.count()
    product_total = Product.objects.count()
    product_on_sale = Product.objects.filter(
        status=ProductStatus.ON_SALE
    ).count()
    today_new = (
        LostFoundItem.objects.filter(created_at__range=(day_start, day_end)).count()
        + Product.objects.filter(created_at__range=(day_start, day_end)).count()
    )
    total_amount = Order.objects.filter(
        status=OrderStatus.COMPLETED
    ).aggregate(total=Sum("amount"))["total"] or 0
    pending_report = Report.objects.filter(
        status=ReportStatus.PENDING
    ).count()

    # 认领成功率
    finished_claims = ClaimApplication.objects.filter(
        status__in=[ClaimStatus.APPROVED, ClaimStatus.REJECTED]
    ).count()
    approved_claims = ClaimApplication.objects.filter(
        status=ClaimStatus.APPROVED
    ).count()
    claim_rate = round(approved_claims / finished_claims * 100, 1) \
        if finished_claims else 0

    metrics = [
        ("信息发布总数", item_total),
        ("商品在售量", product_on_sale),
        ("认领成功率", f"{claim_rate}%"),
        ("今日新增", today_new),
        ("累计成交额(元)", float(total_amount)),
        ("待处理举报", pending_report),
    ]

    # ===== 近 7 日发布趋势（失物 + 商品）=====
    publish_7d = []
    for i in range(6, -1, -1):
        day = today - dt.timedelta(days=i)
        start = dt.datetime.combine(day, dt.time.min)
        end = dt.datetime.combine(day, dt.time.max)
        items = LostFoundItem.objects.filter(
            created_at__range=(start, end)
        ).count()
        products = Product.objects.filter(
            created_at__range=(start, end)
        ).count()
        publish_7d.append({
            "date": day.strftime("%m-%d"),
            "items": items, "products": products,
        })

    # ===== 商品分类分布 =====
    category_rows = Product.objects.values(
        "category__name"
    ).annotate(total=Count("id")).order_by("-total")
    category_pie = [
        {"name": row["category__name"], "value": row["total"]}
        for row in category_rows
    ]

    # ===== 订单状态分布 =====
    order_rows = Order.objects.values(
        "status"
    ).annotate(total=Count("id"))
    order_map = dict(OrderStatus.choices)
    order_bar = [
        {"name": order_map.get(row["status"], row["status"]),
         "value": row["total"]}
        for row in order_rows
    ]

    return render(request, "app01/dashboard.html", {
        "metrics": metrics,
        "publish_7d": publish_7d,
        "category_pie": category_pie,
        "order_bar": order_bar,
        "product_total": product_total,
        "item_total": item_total,
    })
