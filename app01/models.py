# -*- coding: utf-8 -*-
"""校园失物招领与二手交易平台数据模型，共 8 个。"""
import uuid
from datetime import datetime

from django.db import models
from django.contrib.auth.models import User


# ============ 枚举 ============

class ProfileStatus(models.TextChoices):
    NORMAL = "normal", "正常"
    BANNED = "banned", "封禁"


class CategoryScope(models.TextChoices):
    ITEM = "item", "失物分类"
    PRODUCT = "product", "商品分类"


class ItemKind(models.TextChoices):
    LOST = "lost", "寻物启事"
    FOUND = "found", "失物招领"


class ItemStatus(models.TextChoices):
    OPEN = "open", "待认领"
    CLAIMED = "claimed", "认领中"
    RESOLVED = "resolved", "已解决"
    CLOSED = "closed", "已关闭"


class ClaimStatus(models.TextChoices):
    PENDING = "pending", "待审"
    APPROVED = "approved", "通过"
    REJECTED = "rejected", "驳回"
    CANCELLED = "cancelled", "撤回"


class ProductCondition(models.TextChoices):
    BRAND_NEW = "brand_new", "全新"
    LIKE_NEW = "like_new", "九成新"
    GOOD = "good", "八成新"
    FAIR = "fair", "六成新及以下"


class ProductStatus(models.TextChoices):
    ON_SALE = "on_sale", "在售"
    RESERVED = "reserved", "已预订"
    SOLD = "sold", "已售出"
    OFF_SHELF = "off_shelf", "已下架"


class OrderStatus(models.TextChoices):
    PENDING = "pending", "待确认"
    CONFIRMED = "confirmed", "已确认"
    COMPLETED = "completed", "已完成"
    CANCELLED = "cancelled", "已取消"


class TargetType(models.TextChoices):
    ITEM = "item", "失物信息"
    PRODUCT = "product", "商品"
    USER = "user", "用户"


class ReportStatus(models.TextChoices):
    PENDING = "pending", "待处理"
    HANDLED = "handled", "已处理"
    REJECTED = "rejected", "已驳回"


# ============ 模型 ============

class UserProfile(models.Model):
    """用户档案，与内置 User 一对一。"""
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile", verbose_name="用户"
    )
    student_no = models.CharField("学号", max_length=32, blank=True, default="")
    campus = models.CharField("校区", max_length=64, blank=True, default="主校区")
    phone = models.CharField("联系方式", max_length=20, blank=True, default="")
    avatar = models.ImageField("头像", upload_to="avatar/", blank=True, null=True)
    status = models.CharField(
        "状态", max_length=16, choices=ProfileStatus.choices, default=ProfileStatus.NORMAL
    )
    credit_score = models.PositiveIntegerField("信用分", default=100)

    class Meta:
        verbose_name = "用户档案"
        verbose_name_plural = verbose_name

    def __str__(self):
        return f"{self.user.username} 档案"

    @property
    def is_banned(self):
        return self.status == ProfileStatus.BANNED


class Category(models.Model):
    """分类，区分失物分类与商品分类。"""
    name = models.CharField("分类名称", max_length=32)
    scope = models.CharField(
        "适用范围", max_length=16, choices=CategoryScope.choices
    )

    class Meta:
        verbose_name = "分类"
        verbose_name_plural = verbose_name

    def __str__(self):
        return self.name


class LostFoundItem(models.Model):
    """失物招领信息。"""
    publisher = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="items", verbose_name="发布人"
    )
    kind = models.CharField("类型", max_length=16, choices=ItemKind.choices)
    title = models.CharField("标题", max_length=80)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT, related_name="items", verbose_name="分类"
    )
    campus = models.CharField("校区", max_length=64)
    location = models.CharField("地点", max_length=128)
    happen_time = models.DateTimeField("发生时间")
    description = models.TextField("详细描述", blank=True, default="")
    contact = models.CharField("联系方式", max_length=64)
    image = models.ImageField("图片", upload_to="item/", blank=True, null=True)
    status = models.CharField(
        "状态", max_length=16, choices=ItemStatus.choices,
        default=ItemStatus.OPEN, db_index=True,
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "失物信息"
        verbose_name_plural = verbose_name
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def has_pending_claim(self):
        return self.claims.filter(status=ClaimStatus.PENDING).exists()


class ClaimApplication(models.Model):
    """认领申请。"""
    item = models.ForeignKey(
        LostFoundItem, on_delete=models.CASCADE,
        related_name="claims", verbose_name="失物信息",
    )
    applicant = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name="claims", verbose_name="申请人",
    )
    evidence = models.TextField("认领凭证")
    status = models.CharField(
        "状态", max_length=16, choices=ClaimStatus.choices,
        default=ClaimStatus.PENDING, db_index=True,
    )
    reviewer = models.ForeignKey(
        User, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="reviewed_claims", verbose_name="审批人",
    )
    review_note = models.CharField("审批备注", max_length=255, blank=True, default="")
    created_at = models.DateTimeField("申请时间", auto_now_add=True)
    reviewed_at = models.DateTimeField("审批时间", blank=True, null=True)

    class Meta:
        verbose_name = "认领申请"
        verbose_name_plural = verbose_name
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.applicant.username} 认领 {self.item.title}"


class Product(models.Model):
    """二手商品。"""
    seller = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="products", verbose_name="卖家"
    )
    title = models.CharField("标题", max_length=80)
    category = models.ForeignKey(
        Category, on_delete=models.PROTECT,
        related_name="products", verbose_name="分类",
    )
    condition = models.CharField(
        "成色", max_length=16, choices=ProductCondition.choices
    )
    price = models.DecimalField("售价", max_digits=10, decimal_places=2)
    original_price = models.DecimalField(
        "原价", max_digits=10, decimal_places=2, blank=True, null=True
    )
    campus = models.CharField("校区", max_length=64)
    trade_location = models.CharField("交易地点", max_length=128)
    description = models.TextField("描述", blank=True, default="")
    image = models.ImageField("图片", upload_to="item/", blank=True, null=True)
    status = models.CharField(
        "状态", max_length=16, choices=ProductStatus.choices,
        default=ProductStatus.ON_SALE, db_index=True,
    )
    created_at = models.DateTimeField("创建时间", auto_now_add=True)

    class Meta:
        verbose_name = "二手商品"
        verbose_name_plural = verbose_name
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class Order(models.Model):
    """二手订单。"""
    order_no = models.CharField("订单号", max_length=32, unique=True)
    product = models.ForeignKey(
        Product, on_delete=models.PROTECT, related_name="orders", verbose_name="商品"
    )
    buyer = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="buy_orders", verbose_name="买家"
    )
    seller = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="sell_orders", verbose_name="卖家"
    )
    amount = models.DecimalField("金额", max_digits=10, decimal_places=2)
    status = models.CharField(
        "状态", max_length=16, choices=OrderStatus.choices,
        default=OrderStatus.PENDING, db_index=True,
    )
    cancel_reason = models.CharField(
        "取消原因", max_length=255, blank=True, default=""
    )
    created_at = models.DateTimeField("下单时间", auto_now_add=True)
    confirmed_at = models.DateTimeField("确认时间", blank=True, null=True)
    completed_at = models.DateTimeField("完成时间", blank=True, null=True)
    cancelled_at = models.DateTimeField("取消时间", blank=True, null=True)

    class Meta:
        verbose_name = "订单"
        verbose_name_plural = verbose_name
        ordering = ["-created_at"]

    def __str__(self):
        return self.order_no

    @staticmethod
    def generate_order_no():
        return "OD" + datetime.now().strftime("%Y%m%d%H%M%S") + uuid.uuid4().hex[:4].upper()


class Report(models.Model):
    """举报。"""
    reporter = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="reports", verbose_name="举报人"
    )
    target_type = models.CharField(
        "对象类型", max_length=16, choices=TargetType.choices
    )
    item = models.ForeignKey(
        LostFoundItem, on_delete=models.CASCADE,
        blank=True, null=True, related_name="reports", verbose_name="失物信息",
    )
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE,
        blank=True, null=True, related_name="reports", verbose_name="商品",
    )
    target_user = models.ForeignKey(
        User, on_delete=models.CASCADE,
        blank=True, null=True, related_name="user_reports", verbose_name="用户",
    )
    report_type = models.CharField("举报类型", max_length=32)
    description = models.CharField("说明", max_length=255)
    status = models.CharField(
        "状态", max_length=16, choices=ReportStatus.choices,
        default=ReportStatus.PENDING, db_index=True,
    )
    handler = models.ForeignKey(
        User, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="handled_reports", verbose_name="处理人",
    )
    handle_note = models.CharField(
        "处理结论", max_length=255, blank=True, default=""
    )
    created_at = models.DateTimeField("举报时间", auto_now_add=True)
    handled_at = models.DateTimeField("处理时间", blank=True, null=True)

    class Meta:
        verbose_name = "举报"
        verbose_name_plural = verbose_name
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.reporter.username} 举报 {self.target_type}"


class OperationLog(models.Model):
    """操作日志。"""
    operator = models.ForeignKey(
        User, on_delete=models.SET_NULL, blank=True, null=True,
        related_name="operation_logs", verbose_name="操作人",
    )
    action = models.CharField("动作", max_length=32)
    target = models.CharField("对象", max_length=64, blank=True, default="")
    detail = models.CharField("明细", max_length=255, blank=True, default="")
    created_at = models.DateTimeField("时间", auto_now_add=True)

    class Meta:
        verbose_name = "操作日志"
        verbose_name_plural = verbose_name
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} {self.target}"
