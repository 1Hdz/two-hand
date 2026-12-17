# -*- coding: utf-8 -*-
"""订单：列表、下单、确认、收货、取消。"""
import datetime as dt

from django.db import transaction
from django.shortcuts import render

from app01.models import (
    Order, OrderStatus, Product, ProductStatus,
)
from app01.utils.helpers import log_operation
from app01.utils.response import fail, ok


def order_list(request):
    tab = request.GET.get("tab", "buy")
    if tab == "sell":
        orders = Order.objects.filter(seller=request.user)
    else:
        orders = Order.objects.filter(buyer=request.user)
    return render(request, "app01/order_list.html", {
        "orders": orders.select_related("product", "buyer", "seller"),
        "tab": tab,
    })


@transaction.atomic
def order_create(request):
    product = Product.objects.select_for_update().filter(
        id=request.POST.get("product_id")
    ).first()
    if product is None:
        return fail("商品不存在")
    if product.status != ProductStatus.ON_SALE:
        return fail("该商品已被预订或已售出")
    if product.seller_id == request.user.id:
        return fail("不能购买自己发布的商品")

    order = Order.objects.create(
        order_no=Order.generate_order_no(),
        product=product, buyer=request.user, seller=product.seller,
        amount=product.price, status=OrderStatus.PENDING,
    )
    product.status = ProductStatus.RESERVED
    product.save(update_fields=["status"])
    log_operation(request.user, "下单", product.title, order.order_no)
    return ok({"order_no": order.order_no})


@transaction.atomic
def order_confirm(request):
    order = Order.objects.select_for_update().filter(
        id=request.POST.get("order_id")
    ).first()
    if order is None:
        return fail("订单不存在")
    if order.seller_id != request.user.id:
        return fail("只有卖家可以确认订单")
    if order.status != OrderStatus.PENDING:
        return fail("当前订单状态不能确认")
    order.status = OrderStatus.CONFIRMED
    order.confirmed_at = dt.datetime.now()
    order.save(update_fields=["status", "confirmed_at"])
    log_operation(request.user, "确认订单", order.order_no)
    return ok()


@transaction.atomic
def order_receive(request):
    order = Order.objects.select_for_update().filter(
        id=request.POST.get("order_id")
    ).first()
    if order is None:
        return fail("订单不存在")
    if order.buyer_id != request.user.id:
        return fail("只有买家可以确认收货")
    if order.status != OrderStatus.CONFIRMED:
        return fail("卖家尚未确认，不能收货")

    product = Product.objects.select_for_update().get(id=order.product_id)
    order.status = OrderStatus.COMPLETED
    order.completed_at = dt.datetime.now()
    order.save(update_fields=["status", "completed_at"])
    product.status = ProductStatus.SOLD
    product.save(update_fields=["status"])
    log_operation(request.user, "确认收货完成", order.order_no)
    return ok()


@transaction.atomic
def order_cancel(request):
    order = Order.objects.select_for_update().filter(
        id=request.POST.get("order_id")
    ).first()
    if order is None:
        return fail("订单不存在")
    if order.buyer_id != request.user.id and order.seller_id != request.user.id:
        return fail("只有订单当事人可以取消")
    if order.status not in [OrderStatus.PENDING, OrderStatus.CONFIRMED]:
        return fail("当前订单状态不能取消")

    product = Product.objects.select_for_update().get(id=order.product_id)
    order.status = OrderStatus.CANCELLED
    order.cancelled_at = dt.datetime.now()
    order.cancel_reason = request.POST.get("reason", "")
    order.save(update_fields=["status", "cancelled_at", "cancel_reason"])
    product.status = ProductStatus.ON_SALE
    product.save(update_fields=["status"])
    log_operation(request.user, "取消订单", order.order_no)
    return ok()
