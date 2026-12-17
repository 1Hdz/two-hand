# AGENTS.md — 项目协作指引

本文件是 AI/人工协作开发的入口，详细规范见 `docs/` 目录六步文档。

## 项目是什么

校园失物招领与二手交易平台（Django 5 + MySQL 8 单体应用）。两条核心链路：

- 失物：丢—找—认领（发布、检索、认领申请、审批、状态机）
- 二手：卖—买—成交（发布、检索、下单、确认、留痕）

外加举报审核、用户封禁、数据看板。

## 协作铁律

1. 先读现状再改，不凭记忆假设字段、路由、枚举。
2. 契约以 `docs/03-架构接口与数据契约.md` 为准，先改契约再改代码。
3. 业务参数集中在 `config/settings.py`，视图不写死。
4. 多表/状态变更用 `transaction.atomic`，并发敏感用 `select_for_update`。
5. 权限以后端 `request.user.is_staff` 为准，前端按钮显隐不算数。
6. 关键动作写操作日志；统一响应 `{status, data, error, errors}`。
7. 静态资源本地化，不引入外部 CDN。
8. 不擅自删除/移动用户文件，不绕过状态机直接改库。

## 常用命令

```bash
python manage.py makemigrations
python manage.py migrate
python manage.py check
python manage.py runserver
python manage.py shell < scripts/init_data.py     # 初始化超管/分类/演示数据
python manage.py shell < scripts/e2e_check.py    # 页面路由自检
python manage.py shell < scripts/biz_check.py    # 业务链路自检
```

PowerShell 不支持 `<`，改用：`Get-Content scripts\xxx.py -Raw | python manage.py shell`

## 目录速查

- `config/`：项目配置、根路由、PyMySQL 接入
- `app01/models.py`：8 个模型与全部枚举
- `app01/forms.py`：字段与业务校验
- `app01/views/`：按模块拆分的视图
- `app01/utils/`：响应、验证码、中间件、日志、辅助
- `app01/templates/app01/`：母版、页面、part 片段
- `static/`：本地 Bootstrap/ECharts 与样式脚本
- `media/`：物品图与头像（上传内容不入库，仅留 .gitkeep）
- `docs/`：六步流程文档与静态原型

## 提交前检查

`check` 无错误、两个自检脚本通过、`.gitignore` 生效、验收条件逐项核对（见 `docs/01` 第 8 节）。
