# -*- coding: utf-8 -*-
"""根路由：业务路由由 app01 提供，DEBUG 下服务媒体文件。"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path("", include("app01.urls")),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT
    )
