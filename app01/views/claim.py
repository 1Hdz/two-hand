# -*- coding: utf-8 -*-
"""认领申请：提交、通过、驳回。"""
import datetime as dt

from django.db import transaction

from app01.forms import ClaimForm
from app01.models import (
    ClaimApplication, ClaimStatus, ItemKind, ItemStatus, LostFoundItem,
)
from app01.utils.helpers import log_operation
from app01.utils.response import fail, form_errors, ok


@transaction.atomic
def claim_apply(request):
    form = ClaimForm(request.POST)
    if not form.is_valid():
        return form_errors(form)

    item = LostFoundItem.objects.select_for_update().filter(
        id=request.POST.get("item_id")
    ).first()
    if item is None:
        return fail("信息不存在")
    if item.kind != ItemKind.FOUND:
        return fail("只有失物招领信息可以申请认领")
    if item.status != ItemStatus.OPEN:
        return fail("该信息当前不接受认领申请")
    if item.publisher_id == request.user.id:
        return fail("不能认领自己发布的信息")
    if item.claims.filter(
        applicant=request.user, status=ClaimStatus.PENDING
    ).exists():
        return fail("你已提交过认领申请，请勿重复提交")

    claim = ClaimApplication.objects.create(
        item=item, applicant=request.user,
        evidence=form.cleaned_data["evidence"],
    )
    item.status = ItemStatus.CLAIMED
    item.save(update_fields=["status"])
    log_operation(request.user, "提交认领申请", item.title)
    return ok({"claim_id": claim.id})


@transaction.atomic
def claim_approve(request):
    claim = ClaimApplication.objects.select_for_update().filter(
        id=request.POST.get("claim_id")
    ).first()
    if claim is None:
        return fail("申请不存在")
    item = LostFoundItem.objects.select_for_update().get(id=claim.item_id)
    if item.publisher_id != request.user.id and not request.user.is_staff:
        return fail("无权审批该认领申请")
    if claim.status != ClaimStatus.PENDING:
        return fail("该申请已处理")

    claim.status = ClaimStatus.APPROVED
    claim.reviewer = request.user
    claim.reviewed_at = dt.datetime.now()
    claim.save()

    # 其他待审申请自动失效，信息标记已解决
    item.claims.filter(status=ClaimStatus.PENDING).update(
        status=ClaimStatus.CANCELLED
    )
    item.status = ItemStatus.RESOLVED
    item.save(update_fields=["status"])
    log_operation(request.user, "认领审批通过", item.title)
    return ok()


@transaction.atomic
def claim_reject(request):
    claim = ClaimApplication.objects.select_for_update().filter(
        id=request.POST.get("claim_id")
    ).first()
    if claim is None:
        return fail("申请不存在")
    item = LostFoundItem.objects.select_for_update().get(id=claim.item_id)
    if item.publisher_id != request.user.id and not request.user.is_staff:
        return fail("无权审批该认领申请")
    if claim.status != ClaimStatus.PENDING:
        return fail("该申请已处理")

    claim.status = ClaimStatus.REJECTED
    claim.reviewer = request.user
    claim.review_note = request.POST.get("review_note", "")
    claim.reviewed_at = dt.datetime.now()
    claim.save()

    # 信息回到待认领
    item.status = ItemStatus.OPEN
    item.save(update_fields=["status"])
    log_operation(request.user, "认领审批驳回", item.title)
    return ok()
