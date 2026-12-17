# -*- coding: utf-8 -*-
"""端到端测试：页面权限、失物认领、二手订单、举报与封禁。

运行：python manage.py test app01 -v 2
"""
from django.test import Client, TestCase
from django.contrib.auth.models import User
from django.utils import timezone

from app01.models import (
    Category, CategoryScope, ClaimApplication, ClaimStatus, ItemKind,
    ItemStatus, LostFoundItem, OperationLog, Order, OrderStatus, Product,
    ProductCondition, ProductStatus, ProfileStatus, Report, ReportStatus,
    TargetType, UserProfile,
)


class BaseTestCase(TestCase):
    """公共数据：管理员、三个普通用户、两类分类。"""

    def setUp(self):
        self.admin = User.objects.create_superuser("admin", password="admin123")
        self.u1 = User.objects.create_user("u1", password="123456")
        self.u2 = User.objects.create_user("u2", password="123456")
        self.u3 = User.objects.create_user("u3", password="123456")
        for u in [self.u1, self.u2, self.u3]:
            UserProfile.objects.create(user=u, student_no="2024%03d" % u.id)

        self.item_cat = Category.objects.create(
            name="数码电子", scope=CategoryScope.ITEM)
        self.prod_cat = Category.objects.create(
            name="图书教材", scope=CategoryScope.PRODUCT)

        self.c_admin = Client()
        self.c1 = Client()
        self.c2 = Client()
        self.c3 = Client()
        self.c_admin.force_login(self.admin)
        self.c1.force_login(self.u1)
        self.c2.force_login(self.u2)
        self.c3.force_login(self.u3)

    def make_found(self, publisher, title):
        return LostFoundItem.objects.create(
            publisher=publisher, kind=ItemKind.FOUND, title=title,
            category=self.item_cat, campus="主校区", location="图书馆",
            happen_time=timezone.now(), contact="站内私信",
            status=ItemStatus.OPEN,
        )

    def make_lost(self, publisher, title):
        return LostFoundItem.objects.create(
            publisher=publisher, kind=ItemKind.LOST, title=title,
            category=self.item_cat, campus="主校区", location="食堂",
            happen_time=timezone.now(), contact="站内私信",
            status=ItemStatus.OPEN,
        )

    def make_product(self, seller, title):
        return Product.objects.create(
            seller=seller, title=title, category=self.prod_cat,
            condition=ProductCondition.GOOD, price="100.00",
            original_price="200.00", campus="主校区",
            trade_location="校门口", status=ProductStatus.ON_SALE,
        )


# ============ 1. 页面与权限 ============

class PageAccessTests(BaseTestCase):

    def test_anonymous_redirect_to_login(self):
        for url in ["/", "/item/", "/product/", "/order/", "/profile/"]:
            resp = self.client.get(url)
            self.assertEqual(resp.status_code, 302)
            self.assertIn("login", resp["Location"])

    def test_logged_in_pages_ok(self):
        for url in ["/", "/item/", "/product/", "/order/", "/profile/",
                    "/item/table/", "/product/table/"]:
            resp = self.c1.get(url)
            self.assertEqual(resp.status_code, 200, url)

    def test_normal_user_cannot_access_admin(self):
        for url in ["/admin/user/", "/report/", "/admin/log/"]:
            resp = self.c1.get(url)
            self.assertFalse(resp.json()["status"], url)

    def test_admin_pages_ok(self):
        for url in ["/admin/user/", "/report/", "/admin/log/"]:
            resp = self.c_admin.get(url)
            self.assertEqual(resp.status_code, 200, url)


# ============ 2. 失物认领链路 ============

class ClaimFlowTests(BaseTestCase):

    def test_apply_and_approve(self):
        item = self.make_found(self.u1, "招领耳机")
        resp = self.c2.post("/claim/apply/", {
            "item_id": item.id, "evidence": "这是我的耳机，有独特划痕标记"})
        self.assertTrue(resp.json()["status"])
        item.refresh_from_db()
        self.assertEqual(item.status, ItemStatus.CLAIMED)

        # 重复申请被拒
        dup = self.c2.post("/claim/apply/", {
            "item_id": item.id, "evidence": "再次申请凭证内容"})
        self.assertFalse(dup.json()["status"])

        # 发布人审批通过
        claim = ClaimApplication.objects.get(item=item)
        ok = self.c1.post("/claim/approve/", {"claim_id": claim.id})
        self.assertTrue(ok.json()["status"])
        claim.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(claim.status, ClaimStatus.APPROVED)
        self.assertEqual(item.status, ItemStatus.RESOLVED)

    def test_apply_and_reject(self):
        item = self.make_found(self.u1, "招领水杯")
        self.c2.post("/claim/apply/", {
            "item_id": item.id, "evidence": "凭证内容足够五字"})
        claim = ClaimApplication.objects.get(item=item)
        resp = self.c1.post("/claim/reject/", {
            "claim_id": claim.id, "review_note": "特征不符"})
        self.assertTrue(resp.json()["status"])
        claim.refresh_from_db()
        item.refresh_from_db()
        self.assertEqual(claim.status, ClaimStatus.REJECTED)
        self.assertEqual(item.status, ItemStatus.OPEN)

    def test_cannot_claim_lost_kind(self):
        item = self.make_lost(self.u1, "寻物手机")
        resp = self.c2.post("/claim/apply/", {
            "item_id": item.id, "evidence": "凭证内容足够五字"})
        self.assertFalse(resp.json()["status"])

    def test_cannot_claim_own_item(self):
        item = self.make_found(self.u1, "招领书包")
        resp = self.c1.post("/claim/apply/", {
            "item_id": item.id, "evidence": "凭证内容足够五字"})
        self.assertFalse(resp.json()["status"])

    def test_evidence_too_short(self):
        item = self.make_found(self.u1, "招领钥匙")
        resp = self.c2.post("/claim/apply/", {
            "item_id": item.id, "evidence": "短"})
        self.assertIn("errors", resp.json())


# ============ 3. 二手订单链路 ============

class OrderFlowTests(BaseTestCase):

    def test_order_full_flow(self):
        product = self.make_product(self.u1, "二手教材")
        resp = self.c2.post("/order/create/", {"product_id": product.id})
        self.assertTrue(resp.json()["status"])
        order = Order.objects.get(product=product)
        self.assertEqual(order.status, OrderStatus.PENDING)
        product.refresh_from_db()
        self.assertEqual(product.status, ProductStatus.RESERVED)

        # 已预订商品他人不能再下单
        again = self.c3.post("/order/create/", {"product_id": product.id})
        self.assertFalse(again.json()["status"])

        # 卖家确认
        confirm = self.c1.post("/order/confirm/", {"order_id": order.id})
        self.assertTrue(confirm.json()["status"])
        order.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CONFIRMED)

        # 买家收货完成
        receive = self.c2.post("/order/receive/", {"order_id": order.id})
        self.assertTrue(receive.json()["status"])
        order.refresh_from_db()
        product.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.COMPLETED)
        self.assertEqual(product.status, ProductStatus.SOLD)

    def test_cancel_order_releases_product(self):
        product = self.make_product(self.u1, "二手台灯")
        self.c2.post("/order/create/", {"product_id": product.id})
        order = Order.objects.get(product=product)
        resp = self.c2.post("/order/cancel/", {
            "order_id": order.id, "reason": "不想要了"})
        self.assertTrue(resp.json()["status"])
        order.refresh_from_db()
        product.refresh_from_db()
        self.assertEqual(order.status, OrderStatus.CANCELLED)
        self.assertEqual(product.status, ProductStatus.ON_SALE)

    def test_buy_own_product_rejected(self):
        product = self.make_product(self.u1, "自己的书")
        resp = self.c1.post("/order/create/", {"product_id": product.id})
        self.assertFalse(resp.json()["status"])

    def test_buyer_cannot_confirm(self):
        product = self.make_product(self.u1, "二手自行车")
        self.c2.post("/order/create/", {"product_id": product.id})
        order = Order.objects.get(product=product)
        resp = self.c2.post("/order/confirm/", {"order_id": order.id})
        self.assertFalse(resp.json()["status"])


# ============ 4. 举报审核与用户封禁 ============

class ReportAndBanTests(BaseTestCase):

    def test_report_handle_with_link_action(self):
        product = self.make_product(self.u1, "可疑商品")
        resp = self.c2.post("/report/submit/", {
            "target_type": TargetType.PRODUCT, "target_id": product.id,
            "report_type": "疑似诈骗", "description": "要求线下转账"})
        self.assertTrue(resp.json()["status"])

        # 重复举报被拒
        dup = self.c2.post("/report/submit/", {
            "target_type": TargetType.PRODUCT, "target_id": product.id,
            "report_type": "疑似诈骗", "description": "再次举报内容"})
        self.assertFalse(dup.json()["status"])

        report = Report.objects.get(product=product)
        handle = self.c_admin.post("/report/handle/", {
            "report_id": report.id, "action": "handle",
            "do_action": "1", "note": "情况属实"})
        self.assertTrue(handle.json()["status"])
        report.refresh_from_db()
        product.refresh_from_db()
        self.assertEqual(report.status, ReportStatus.HANDLED)
        self.assertEqual(product.status, ProductStatus.OFF_SHELF)

    def test_report_reject_keeps_product(self):
        product = self.make_product(self.u1, "正常商品")
        self.c2.post("/report/submit/", {
            "target_type": TargetType.PRODUCT, "target_id": product.id,
            "report_type": "其他", "description": "误点举报说明"})
        report = Report.objects.get(product=product)
        resp = self.c_admin.post("/report/handle/", {
            "report_id": report.id, "action": "reject", "note": "不成立"})
        self.assertTrue(resp.json()["status"])
        report.refresh_from_db()
        product.refresh_from_db()
        self.assertEqual(report.status, ReportStatus.REJECTED)
        self.assertEqual(product.status, ProductStatus.ON_SALE)

    def test_ban_and_unban(self):
        ban = self.c_admin.post("/admin/user/ban/", {"id": self.u2.id})
        self.assertTrue(ban.json()["status"])
        self.u2.profile.refresh_from_db()
        self.assertEqual(self.u2.profile.status, ProfileStatus.BANNED)

        # 不能封禁自己
        self_ban = self.c_admin.post("/admin/user/ban/",
                                     {"id": self.admin.id})
        self.assertFalse(self_ban.json()["status"])

        unban = self.c_admin.post("/admin/user/unban/", {"id": self.u2.id})
        self.assertTrue(unban.json()["status"])
        self.u2.profile.refresh_from_db()
        self.assertEqual(self.u2.profile.status, ProfileStatus.NORMAL)

    def test_normal_user_cannot_handle_report(self):
        product = self.make_product(self.u1, "商品")
        self.c2.post("/report/submit/", {
            "target_type": TargetType.PRODUCT, "target_id": product.id,
            "report_type": "违规", "description": "举报说明内容"})
        report = Report.objects.get(product=product)
        resp = self.c2.post("/report/handle/", {
            "report_id": report.id, "action": "handle"})
        self.assertFalse(resp.json()["status"])

    def test_operation_log_written(self):
        product = self.make_product(self.u1, "记录日志的商品")
        self.c2.post("/order/create/", {"product_id": product.id})
        self.assertTrue(OperationLog.objects.filter(action="下单").exists())
