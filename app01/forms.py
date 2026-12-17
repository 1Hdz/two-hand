# -*- coding: utf-8 -*-
"""表单与字段、业务校验。"""
from django import forms

from app01.models import (
    Category, CategoryScope, LostFoundItem, Product, TargetType,
)


def apply_bootstrap(form):
    """给表单控件统一注入 Bootstrap 样式类：下拉用 form-select，其余用 form-control。"""
    for field in form.fields.values():
        old_class = field.widget.attrs.get("class", "")
        if isinstance(field.widget, forms.Select):
            field.widget.attrs["class"] = (old_class + " form-select").strip()
        else:
            field.widget.attrs["class"] = (old_class + " form-control").strip()


class ItemForm(forms.ModelForm):
    """失物信息表单。"""

    class Meta:
        model = LostFoundItem
        fields = [
            "kind", "title", "category", "campus", "location",
            "happen_time", "description", "contact", "image",
        ]
        widgets = {
            "happen_time": forms.DateTimeInput(
                attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"
            ),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(
            scope=CategoryScope.ITEM
        )
        for name in ["title", "campus", "location", "happen_time", "contact"]:
            self.fields[name].required = True
        self.fields["category"].empty_label = "请选择分类"
        self.fields["kind"].initial = "lost"
        apply_bootstrap(self)


class ClaimForm(forms.Form):
    """认领申请表单。"""
    evidence = forms.CharField(
        label="认领凭证", widget=forms.Textarea(attrs={"rows": 3}),
        min_length=5,
        error_messages={"min_length": "请填写至少 5 个字的认领凭证"},
    )


class ProductForm(forms.ModelForm):
    """二手商品表单。"""

    class Meta:
        model = Product
        fields = [
            "title", "category", "condition", "price", "original_price",
            "campus", "trade_location", "description", "image",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(
            scope=CategoryScope.PRODUCT
        )
        self.fields["category"].empty_label = "请选择分类"
        self.fields["condition"].initial = "good"
        apply_bootstrap(self)

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price <= 0:
            raise forms.ValidationError("商品价格必须为正数")
        return price


class ReportForm(forms.Form):
    """举报表单。"""
    target_type = forms.ChoiceField(
        label="对象类型", choices=TargetType.choices
    )
    report_type = forms.CharField(label="举报类型", max_length=32)
    description = forms.CharField(
        label="举报说明", widget=forms.Textarea(attrs={"rows": 3}),
        max_length=255,
    )
