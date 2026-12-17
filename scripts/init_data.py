# -*- coding: utf-8 -*-
"""初始化：超级用户、分类、演示用户。可重复执行。
注意：通过 manage.py shell 管道执行时，每个复合语句(if/for)块后必须留空行。"""
from django.contrib.auth.models import User

from app01.models import Category, CategoryScope, UserProfile

if not User.objects.filter(username="admin").exists():
    User.objects.create_superuser("admin", "admin@example.com", "admin123")
    print("创建超级用户 admin / admin123")

for name in ["数码电子", "校园卡", "钥匙", "箱包", "其他"]:
    Category.objects.get_or_create(name=name, scope=CategoryScope.ITEM)

for name in ["数码电子", "图书教材", "生活用品", "运动户外", "其他"]:
    Category.objects.get_or_create(name=name, scope=CategoryScope.PRODUCT)

_item_count = Category.objects.filter(scope=CategoryScope.ITEM).count()
_prod_count = Category.objects.filter(scope=CategoryScope.PRODUCT).count()
print("分类就绪：失物", _item_count, "个，商品", _prod_count, "个")

for pair in [("zhangsan", "2024001"), ("lisi", "2024002"), ("wangwu", "2024003")]:
    username = pair[0]
    student_no = pair[1]
    if not User.objects.filter(username=username).exists():
        u = User.objects.create_user(username, password="123456")
        UserProfile.objects.create(user=u, student_no=student_no, campus="主校区")

print("演示用户就绪：zhangsan / lisi / wangwu，密码均为 123456")
