# -*- coding: utf-8 -*-
"""视图汇总导出，路由统一从 app01.views 引用。"""
from app01.views.auth_view import captcha_image, login_view, logout_view
from app01.views.dashboard import dashboard
from app01.views.item import (
    item_close, item_delete, item_detail, item_list,
    item_save, item_table,
)
from app01.views.claim import claim_apply, claim_approve, claim_reject
from app01.views.product import (
    product_delete, product_detail, product_list,
    product_off_shelf, product_save, product_table,
)
from app01.views.order import (
    order_cancel, order_confirm, order_create,
    order_list, order_receive,
)
from app01.views.report import report_handle, report_list, report_submit
from app01.views.user_admin import (
    log_list, user_admin_list, user_ban, user_unban,
)
from app01.views.profile import profile_view
