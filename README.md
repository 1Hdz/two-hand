# 校园二手交易与失物招领平台

> 一个基于 Django + MySQL 的校园综合服务平台。以**二手交易「发布—下单—确认—收货」**为主线，同时整合**失物招领「丢失—检索—认领」**，并提供举报审核、用户封禁与 ECharts 数据看板。

项目按软件工程六步交付（需求 → 原型 → 架构 → 规范 → 开发 → 测试），完整过程文档见 [`docs/`](docs/)。

---

## 一、核心业务流程

### 1. 二手交易链路

```mermaid
stateDiagram-v2
    [*] --> 在售: 卖家发布商品
    在售 --> 已预订: 买家下单（锁定商品）
    已预订 --> 已确认: 卖家确认订单
    已确认 --> 已售出: 买家确认收货
    已预订 --> 在售: 取消订单（释放商品）
    已确认 --> 在售: 取消订单（释放商品）
    已售出 --> [*]
    在售 --> 已下架: 卖家下架 / 管理员处置
    已预订 --> 已下架: 管理员处置
```

订单状态机：`待确认 → 已确认 → 已完成`，`待确认 / 已确认` 可转 `已取消`。

关键规则：

- 下单使用 `select_for_update()` 行锁，商品状态同步改为「已预订」，防止并发重复下单。
- 只有卖家能确认订单，只有买家能确认收货，取消订单后商品自动回到「在售」。
- 全流程写入操作日志，可追溯每一笔流转。

### 2. 失物认领链路

```mermaid
stateDiagram-v2
    [*] --> 待认领: 发布寻物启事 / 失物招领
    待认领 --> 认领中: 他人提交认领申请
    认领中 --> 已解决: 发布人审批通过
    认领中 --> 待认领: 审批驳回
    认领中 --> 已关闭: 关闭信息
```

- 仅「失物招领」类型可被认领，「寻物启事」不可认领，也不能认领自己发布的信息。
- 认领凭证至少 5 个字；审批通过后其余待审申请自动失效。

### 3. 违规处置链路

举报对象支持**失物信息 / 商品 / 用户**三类。管理员审核通过时可选择联动处置：下架商品、关闭信息或封禁用户；审核驳回则保持原状。

---

## 二、功能清单

| 模块 | 主要功能 |
| --- | --- |
| 二手交易 | 商品发布、编辑、下架、删除；分类 / 成色 / 校区 / 价格区间 / 关键词组合筛选；商品详情与图片 |
| 交易订单 | 在线下单、卖家确认、买家收货、取消订单；「我买到的 / 我卖出的」双视图 |
| 失物招领 | 寻物启事与失物招领发布；类型 / 分类 / 校区 / 日期 / 关键词检索；详情查看 |
| 认领管理 | 认领申请、凭证校验、审批通过与驳回、重复申请拦截 |
| 举报审核 | 三类对象举报、待处理去重、审核通过与驳回、联动下架 / 封禁 |
| 用户管理 | 用户档案（学号 / 校区 / 联系方式 / 头像）、信用分、封禁与解封 |
| 数据看板 | 指标卡、近 7 日发布趋势双折线、分类占比饼图、订单状态柱状图 |
| 操作日志 | 记录操作人、动作、对象、明细与时间，后台只读查询 |
| 安全机制 | 图形验证码登录、登录拦截中间件、封禁用户强制下线、CSRF 防护 |

---

## 三、技术栈

| 层次 | 技术选型 |
| --- | --- |
| 后端框架 | Django 5.2（Python 3.10） |
| 数据库 | MySQL 5.7，驱动 PyMySQL |
| 前端 | Bootstrap 5 + 原生 JavaScript（Fetch/Ajax）+ Django 模板 |
| 图表 | ECharts 5 |
| 图片处理 | Pillow（验证码绘制、图片上传） |
| 依赖管理 | pip + requirements.txt |

前端所有静态资源（Bootstrap、ECharts、图标样式）均已本地化存放于 `static/lib/`，**无需联网即可运行**。

---

## 四、系统架构

```mermaid
flowchart TD
    A[浏览器 / Bootstrap + ECharts] -->|HTTP / Ajax JSON| B[Django 视图层 app01/views]
    B --> C[表单校验 forms.py]
    B --> D[工具层 utils：响应 / 验证码 / 中间件 / 分页 / 日志]
    C --> E[模型层 models.py 8 张表]
    D --> E
    E --> F[(MySQL campus_market)]
```

分层约定：

- **视图层**只做参数接收、权限判断、事务编排与响应，不写 SQL。
- **表单层**统一字段校验与业务规则（如价格必须为正、凭证最少 5 字）。
- **工具层**提供统一响应格式 `{status, data | error | errors}`、验证码、登录拦截、分页与日志。
- 业务写操作统一 `transaction.atomic`，并对关键行加锁。

### 统一接口响应契约

| 场景 | 返回结构 | HTTP 状态 |
| --- | --- | --- |
| 成功 | `{"status": true, "data": {...}}` | 200 |
| 业务失败 | `{"status": false, "error": "提示文案"}` | 200 |
| 字段校验失败 | `{"status": false, "errors": {"字段": ["错误信息"]}}` | 200 |

业务错误一律返回 200，由前端读取 `status` 判断，避免误报 500。

---

## 五、数据模型

共 8 张业务表：

| 模型 | 说明 | 关键字段 |
| --- | --- | --- |
| `UserProfile` | 用户档案（与内置 User 一对一） | 学号、校区、联系方式、头像、状态、信用分 |
| `Category` | 分类（区分失物 / 商品两个作用域） | 名称、适用范围 |
| `LostFoundItem` | 失物信息 | 发布人、类型（寻物/招领）、标题、分类、校区、地点、发生时间、联系方式、状态 |
| `ClaimApplication` | 认领申请 | 关联信息、申请人、认领凭证、状态、审批人、审批备注 |
| `Product` | 二手商品 | 卖家、标题、分类、成色、售价、原价、校区、交易地点、图片、状态 |
| `Order` | 交易订单 | 订单号（唯一）、商品、买家、卖家、金额、状态、取消原因、各节点时间 |
| `Report` | 举报 | 举报人、对象类型、关联信息/商品/用户、举报类型、说明、状态、处理人 |
| `OperationLog` | 操作日志 | 操作人、动作、对象、明细、时间 |

主要枚举取值：

- 失物状态：`open` 待认领 / `claimed` 认领中 / `resolved` 已解决 / `closed` 已关闭
- 认领状态：`pending` 待审 / `approved` 通过 / `rejected` 驳回 / `cancelled` 撤回
- 商品状态：`on_sale` 在售 / `reserved` 已预订 / `sold` 已售出 / `off_shelf` 已下架
- 订单状态：`pending` 待确认 / `confirmed` 已确认 / `completed` 已完成 / `cancelled` 已取消
- 举报状态：`pending` 待处理 / `handled` 已处理 / `rejected` 已驳回

---

## 六、接口清单

| 模块 | 方法与路径 | 说明 |
| --- | --- | --- |
| 认证 | `GET/POST /login/` | 登录（含图形验证码） |
| | `GET /logout/` | 注销 |
| | `GET /captcha/image/` | 验证码图片 |
| 看板 | `GET /` | 数据看板 |
| 失物 | `GET /item/` | 列表与检索 |
| | `GET /item/detail/` | 详情 |
| | `GET/POST /item/save/` | 新增 / 编辑 |
| | `POST /item/delete/`、`/item/close/` | 删除 / 关闭 |
| 认领 | `POST /claim/apply/` | 提交认领申请 |
| | `POST /claim/approve/`、`/claim/reject/` | 审批通过 / 驳回 |
| 商品 | `GET /product/` | 列表与检索 |
| | `GET /product/detail/` | 详情 |
| | `GET/POST /product/save/` | 新增 / 编辑 |
| | `POST /product/off_shelf/`、`/product/delete/` | 下架 / 删除 |
| 订单 | `GET /order/?tab=buy\|sell` | 买入 / 卖出订单 |
| | `POST /order/create/` | 下单 |
| | `POST /order/confirm/`、`/order/receive/`、`/order/cancel/` | 确认 / 收货 / 取消 |
| 举报 | `GET /report/` | 举报列表（管理员） |
| | `POST /report/submit/` | 提交举报 |
| | `POST /report/handle/` | 审核处理（管理员） |
| 后台 | `GET /admin/user/` | 用户管理（管理员） |
| | `POST /admin/user/ban/`、`/admin/user/unban/` | 封禁 / 解封 |
| | `GET /admin/log/` | 操作日志（管理员） |
| 个人 | `GET/POST /profile/` | 个人中心与资料修改 |

---

## 七、目录结构

```
campus-market/
├── manage.py
├── requirements.txt
├── AGENTS.md                  # 协作与开发规范入口
├── config/                    # 项目配置
│   ├── settings.py            # 数据库、静态资源、业务参数
│   ├── urls.py                # 根路由（含媒体文件服务）
│   └── __init__.py            # PyMySQL 适配 MySQLdb
├── app01/
│   ├── models.py              # 8 个数据模型
│   ├── forms.py               # 表单、字段校验、样式注入
│   ├── urls.py                # 业务路由
│   ├── views/                 # 视图（按模块拆分）
│   │   ├── auth_view.py       # 登录、注销、验证码
│   │   ├── dashboard.py       # 数据看板聚合
│   │   ├── item.py            # 失物信息
│   │   ├── claim.py           # 认领审批
│   │   ├── product.py         # 二手商品
│   │   ├── order.py           # 订单流转
│   │   ├── report.py          # 举报审核
│   │   ├── user_admin.py      # 用户管理与日志
│   │   └── profile.py         # 个人中心
│   ├── utils/                 # 响应封装、验证码、中间件、分页、日志
│   ├── templates/app01/       # 页面模板（含 part 片段）
│   ├── migrations/            # 数据库迁移
│   └── tests.py               # 18 个端到端测试
├── static/
│   ├── lib/                   # 本地 Bootstrap、ECharts
│   ├── css/app.css
│   └── js/common.js           # 请求封装、提示、字段错误、分页
├── media/                     # 上传图片（运行后生成）
├── scripts/
│   ├── init_data.py           # 管理员、分类、演示用户
│   └── demo_data.py           # 演示失物与商品
└── docs/                      # 六步工程文档与静态原型
```

---

## 八、快速开始

### 环境要求

- Python 3.10+
- MySQL 5.7+
- 操作系统：Windows / macOS / Linux 均可

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 创建数据库

```sql
CREATE DATABASE campus_market DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
```

数据库连接在 `config/settings.py` 的 `DATABASES` 中配置，默认 `127.0.0.1:3306`、用户 `root`、密码 `123456`，请按本机实际情况修改。

### 3. 执行迁移

```bash
python manage.py migrate
```

### 4. 初始化数据

创建管理员账号、失物与商品分类、三个演示用户（可重复执行）：

```bash
python manage.py shell -c "exec(open('scripts/init_data.py', encoding='utf-8').read())"
```

可选：载入演示业务数据（6 条失物信息、6 件商品）：

```bash
python manage.py shell -c "exec(open('scripts/demo_data.py', encoding='utf-8').read())"
```

### 5. 启动服务

```bash
python manage.py runserver
```

浏览器访问 <http://127.0.0.1:8000/>，未登录会自动跳转到登录页。

---

## 九、演示账号

| 角色 | 用户名 | 密码 | 说明 |
| --- | --- | --- | --- |
| 管理员 | `admin` | `admin123` | 可访问举报审核、用户管理、操作日志 |
| 普通用户 | `zhangsan` | `123456` | 已发布失物与商品 |
| 普通用户 | `lisi` | `123456` | 已发布失物与商品 |
| 普通用户 | `wangwu` | `123456` | 已发布失物与商品 |

> 建议首次登录后立即修改密码。管理后台入口为导航栏「后台管理」下拉菜单，未使用 Django 内置 admin。

---

## 十、测试

```bash
python manage.py test app01
```

共 **18 个端到端测试**，覆盖四个维度：

| 测试类 | 覆盖内容 |
| --- | --- |
| `PageAccessTests` | 未登录跳转、登录后页面可达、普通用户禁止访问后台 |
| `ClaimFlowTests` | 认领申请与审批通过 / 驳回、重复申请拦截、类型与归属校验、凭证长度校验 |
| `OrderFlowTests` | 下单锁定商品、卖家确认、买家收货、取消释放商品、越权操作拦截 |
| `ReportAndBanTests` | 举报提交与去重、审核联动下架、驳回保持原状、封禁 / 解封、操作日志落库 |

期望结果：

```
Ran 18 tests in ~16s

OK
```

---

## 十一、项目文档

| 步骤 | 文档 |
| --- | --- |
| 1 需求分析 PRD 与验收条件 | [docs/01-PRD与验收条件.md](docs/01-PRD与验收条件.md) |
| 2 界面原型与页面规格 | [docs/02-界面原型与页面规格.md](docs/02-界面原型与页面规格.md)、[静态原型](docs/prototype/index.html) |
| 3 架构、接口与数据契约 | [docs/03-架构接口与数据契约.md](docs/03-架构接口与数据契约.md) |
| 4 项目规范、权限与检查 | [docs/04-Agent项目规范.md](docs/04-Agent项目规范.md)、[AGENTS.md](AGENTS.md) |
| 5 任务拆解与开发记录 | 代码提交历史 + `AGENTS.md` |
| 6 测试与交付 | 本 README + `app01/tests.py` |

---

## 十二、已知限制

- `settings.py` 中的 `SECRET_KEY`、`DEBUG=True` 与数据库密码仅适用于本地开发，部署到公网前必须改为环境变量并关闭调试。
- 商品金额为线上约定金额，项目不接入真实支付，交易在确认收货后即视为完成。
- 图片存储使用本地 `media/` 目录，生产环境建议替换为对象存储。
- 尚未实现站内消息通知，订单与认领状态变更需进入对应列表查看。

---

## 许可证

本项目仅用于课程学习与技术实践。
