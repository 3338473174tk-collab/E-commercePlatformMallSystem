# 聚宝商城 - 全栈电商平台

基于 **Vue 3 + TypeScript + Element Plus** 前端 + **FastAPI + SQLAlchemy** 后端的现代化全栈电商系统，具备完整的商品、订单、库存、秒杀、权限管理能力。

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Vue 3 + TypeScript + Vite + Element Plus + Pinia + Vue Router + ECharts |
| 后端 | FastAPI + SQLAlchemy 2.0 + Pydantic v2 + python-jose(JWT) + bcrypt |
| 数据库 | MySQL 8.0（默认 SQLite，零配置即可运行） |
| 缓存 | Redis 7（不可用时自动降级为内存缓存） |
| 搜索 | Elasticsearch 8（不可用时自动降级为 SQL 模糊搜索） |
| 部署 | Docker + Docker Compose + Nginx |

## 核心功能

### 用户端
- 注册 / 登录（JWT 认证，bcrypt 密码哈希）
- 商品分类、商品列表（筛选/排序/分页）、商品详情（SKU 切换）
- 全文搜索（ES / SQL 降级）
- 购物车、收货地址管理
- 订单下单、支付、取消、确认收货、订单详情
- 限时秒杀（原子库存扣减、防超卖、防刷）
- 商品评价

### 管理端
- 仪表盘（销售额趋势、订单状态分布、热销 TOP、分类占比，ECharts 可视化）
- 商品管理（CRUD、上下架）
- 分类管理（树形结构）
- 库存管理（出入库、库存预警、出入库记录）
- 订单管理（发货、退款释放库存）
- 秒杀活动管理
- 用户管理（启禁用）
- 角色权限管理（RBAC，权限树分配）
- 评价审核
- 操作日志

## 快速开始

### 方式一：本地运行（推荐开发）

#### 后端

```bash
cd backend
pip install -r requirements.txt

# 默认使用 SQLite，无需配置数据库
# 如需 MySQL/Redis/ES，复制 .env.example 为 .env 并修改
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

启动后访问：http://127.0.0.1:8000/api/docs （Swagger 文档）

默认超管账号：`admin / admin123456`

#### 前端

```bash
cd frontend
npm install
npm run dev
```

访问：http://localhost:5173

### 方式二：Docker Compose（一键部署）

```bash
docker-compose up -d --build
```

- 前端：http://localhost:8080
- 后端：http://localhost:8000
- API 文档：http://localhost:8000/api/docs

## 降级策略

系统设计了完善的降级机制，确保在缺少中间件时仍可正常运行：

| 组件 | 不可用时的降级方案 |
|------|-------------------|
| MySQL | 使用 SQLite（默认） |
| Redis | 内存缓存（带线程安全原子扣减） |
| Elasticsearch | SQL LIKE 模糊搜索 |

秒杀库存扣减：Redis 可用时用 Lua 脚本原子扣减，不可用时用内存缓存原子扣减，最终降级到数据库原子 UPDATE。

## 项目结构

```
.
├── backend/
│   ├── app/
│   │   ├── api/v1/          # API 路由（含 admin 子路由）
│   │   ├── core/            # 配置、数据库、安全、Redis、ES、异常
│   │   ├── models/          # SQLAlchemy 模型（17 张表）
│   │   ├── schemas/         # Pydantic 校验模型
│   │   ├── services/        # 业务逻辑层
│   │   ├── middleware/      # 请求日志中间件
│   │   ├── main.py          # FastAPI 入口
│   │   └── init_db.py       # 数据库初始化
│   ├── tests/               # 测试（业务流程 + 并发）
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/             # Axios 封装 + 接口模块
│   │   ├── components/      # 公共组件
│   │   ├── layouts/         # 用户端/管理端布局
│   │   ├── router/          # 路由 + 权限守卫
│   │   ├── stores/          # Pinia 状态管理
│   │   ├── styles/          # 全局样式
│   │   └── views/           # 页面（user + admin）
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
└── docker-compose.yml
```

## 库存防超卖设计

- **普通商品**：使用数据库原子 SQL `UPDATE ... WHERE stock >= qty`，通过 `rowcount` 判断库存是否充足，天然防超卖。
- **秒杀商品**：优先使用 Redis Lua 脚本原子扣减（返回 -1 key 不存在 / -2 已售罄 / ≥0 扣减成功剩余值）；Redis 不可用时使用内存缓存的 `atomic_decr_if_positive`（加锁线程安全）；最终降级数据库原子扣减。

## API 响应格式

统一响应：

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

错误码 `code != 0` 表示失败，详见 `backend/app/core/error_codes.py`。

## 测试

```bash
cd backend
# 业务流程测试
python tests/test_flow.py
# 并发超卖测试
python tests/test_concurrency.py
```

已验证：注册→登录→加购→下单→支付完整闭环；秒杀 14 并发抢 10 件库存不超卖；普通库存 20 并发扣 10 件不超卖。

## 许可证

MIT
