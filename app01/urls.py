# -*- coding: utf-8 -*-
from django.urls import path

from app01 import views

urlpatterns = [
    # 认证
    path("login/", views.login_view),
    path("logout/", views.logout_view),
    path("captcha/image/", views.captcha_image),
    # 看板
    path("", views.dashboard),

    # 失物信息
    path("item/", views.item_list),
    path("item/table/", views.item_table),
    path("item/detail/", views.item_detail),
    path("item/save/", views.item_save),
    path("item/delete/", views.item_delete),
    path("item/close/", views.item_close),

    # 认领
    path("claim/apply/", views.claim_apply),
    path("claim/approve/", views.claim_approve),
    path("claim/reject/", views.claim_reject),

    # 二手商品
    path("product/", views.product_list),
    path("product/table/", views.product_table),
    path("product/detail/", views.product_detail),
    path("product/save/", views.product_save),
    path("product/delete/", views.product_delete),
    path("product/off_shelf/", views.product_off_shelf),

    # 订单
    path("order/", views.order_list),
    path("order/create/", views.order_create),
    path("order/confirm/", views.order_confirm),
    path("order/receive/", views.order_receive),
    path("order/cancel/", views.order_cancel),

    # 举报
    path("report/", views.report_list),
    path("report/submit/", views.report_submit),
    path("report/handle/", views.report_handle),

    # 后台用户与日志
    path("admin/user/", views.user_admin_list),
    path("admin/user/ban/", views.user_ban),
    path("admin/user/unban/", views.user_unban),
    path("admin/log/", views.log_list),

    # 个人中心
    path("profile/", views.profile_view),
]
