# -*- coding: utf-8 -*-
"""演示业务数据：失物信息、商品。可重复执行。复合语句块后留空行。"""
from django.contrib.auth.models import User
from django.utils import timezone

from app01.models import (
    Category, CategoryScope, ItemKind, ItemStatus,
    ProductCondition, ProductStatus, LostFoundItem, Product,
)

users = {u.username: u for u in User.objects.all()}
item_cats = {c.name: c for c in Category.objects.filter(scope=CategoryScope.ITEM)}
prod_cats = {c.name: c for c in Category.objects.filter(scope=CategoryScope.PRODUCT)}

# 失物信息：(发布人, 类型, 标题, 分类, 地点, 描述)
item_rows = [
    ("zhangsan", ItemKind.LOST, "黑色双肩包", "箱包", "图书馆三楼", "包内有课本和水杯，急用"),
    ("zhangsan", ItemKind.LOST, "一串钥匙", "钥匙", "东校区食堂", "钥匙扣是蓝色小熊"),
    ("lisi", ItemKind.FOUND, "学生校园卡", "校园卡", "操场看台", "卡号尾号 20528"),
    ("lisi", ItemKind.FOUND, "白色无线耳机", "数码电子", "教学楼B座", "充电盒有轻微划痕"),
    ("wangwu", ItemKind.LOST, "黑色手机", "数码电子", "西校区宿舍", "手机壳背面有贴纸"),
    ("wangwu", ItemKind.FOUND, "透明水杯", "其他", "主校区食堂二楼", "杯内还有半杯茶"),
]

for row in item_rows:
    title = row[2]
    if not LostFoundItem.objects.filter(title=title).exists():
        LostFoundItem.objects.create(
            publisher=users[row[0]], kind=row[1], title=title,
            category=item_cats[row[3]], location=row[4],
            description=row[5], campus="主校区", status=ItemStatus.OPEN,
            happen_time=timezone.now(), contact="站内私信联系",
        )

# 商品：(卖家, 标题, 分类, 成色, 价格, 原价, 地点, 描述)
product_rows = [
    ("zhangsan", "高等数学教材(第八版)", "图书教材", ProductCondition.GOOD, 15, 45, "图书馆门口", "无笔记，书脊完好"),
    ("zhangsan", "机械键盘 青轴", "数码电子", ProductCondition.LIKE_NEW, 89, 199, "东校区", "用了半年，手感好"),
    ("wangwu", "山地自行车", "运动户外", ProductCondition.GOOD, 320, 899, "西校区车棚", "变速正常，刚换刹车"),
    ("wangwu", "护眼台灯", "生活用品", ProductCondition.BRAND_NEW, 39, 79, "主校区", "三档调光，全新未拆"),
    ("lisi", "考研英语真题集", "图书教材", ProductCondition.GOOD, 25, 68, "教学楼", "近五年真题，含解析"),
    ("lisi", "羽毛球拍", "运动户外", ProductCondition.FAIR, 50, 160, "体育馆", "送两个球，线刚换"),
]

for row in product_rows:
    title = row[1]
    if not Product.objects.filter(title=title).exists():
        Product.objects.create(
            seller=users[row[0]], title=title, category=prod_cats[row[2]],
            condition=row[3], price=row[4], original_price=row[5],
            trade_location=row[6], description=row[7],
            campus="主校区", status=ProductStatus.ON_SALE,
        )

print("失物信息数量：", LostFoundItem.objects.count())
print("商品数量：", Product.objects.count())
