# 社区共办手作课组桌摆位核对

小棠社区文化站四人活动布置组，为共办手作课在六间教室拼组桌的纯后端工作流。不同合作社按人数交桌数、组桌尺寸和材料往返距离。平均布局会掩盖常见小桌阵和较分散的大桌阵，活动前又得逐间对照纸图。把常用摆位家族与需现场复尺的布局交给布置组，按带尺走查额度跨教室排程。

## 本机启动

```bash
cp .env.example .env
python3 -c 'import pathlib,secrets; p=pathlib.Path(".env"); s=p.read_text(); p.write_text(s.replace("replace-with-a-random-string-of-32-or-more-characters",secrets.token_hex(32))); p.chmod(0o600)'
docker compose up -d --build --wait
curl --fail http://127.0.0.1:18332/healthz
curl --fail http://127.0.0.1:18332/api/workflow
```

直接访问 API 使用端口 19332，通过网关使用 18332，PostgreSQL 映射至 17832。所有对外端口绑定到回环地址。`/openapi.json` 提供请求与响应结构。Redis、PostgreSQL、API、后台作业和 Nginx 网关各自带健康检查。

首次启动会按 `SEED_DEMO=true` 准备 `xiaotang-shared-workshop-T21.csv` 的合成观测及三种角色。可在容器里执行 `docker compose exec -T backend python -m scripts.seed_demo` 重跑装载。密码 `Local-workshop-2026!` 仅供本地演示。非演示部署应设置独立的 `JWT_SECRET` 和 `POSTGRES_PASSWORD`，禁用 `SEED_DEMO`，并按部署环境配置 TLS。手工清理使用 `docker compose down`。只有明确要清除本地数据时才加 `-v`。

| 用户 | 角色权限 |
|---|---|
| analyst | 导入观测、提交计算、浏览并下载已发布产物 |
| reviewer | 审核门槛、记录最终结论、读取审计、下载已发布产物 |
| reader | 查看观测、运行摘要和已发布产物 |

## 按班次交接

1. 分析员在 08:30 从 `POST /api/auth/login` 获得令牌。
2. 值班员通过 `GET /api/community-workshop-table-layouts` 定位 `xiaotang-shared-workshop-T21.csv`。自有批次通过 `POST /api/community-workshop-table-layouts` 以名称和 JSON 行导入。
3. 通过 `POST /api/runs` 提交 `dataset_id` 及可选 `parameters`。重复请求复用 `Idempotency-Key`。
4. 运行从 `queued` 进入 `running`，最终保存 `succeeded` 或 `failed`。使用 `GET /api/runs/{id}` 获取结果。该结果的 `handoff.review_ids` 列出待复核项。
5. 审核员检查 HDBSCAN 层次密度聚类 指标 `holdout_layout_support`。门槛为 ≥ 0.68，低质量输出只能拒绝。
6. 审核员向 `PUT /api/runs/{id}/review` 写入 `approve` 或 `reject` 及说明。
7. 下游从 `GET /api/runs/{id}/release` 取带输入 SHA-256 的发布清单，并从同前缀的 `release.csv` 获取观测级或特征级交付。

登录请求样例

```bash
curl --fail http://127.0.0.1:18332/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"analyst","password":"Local-workshop-2026!"}'
```

后续请求需提供 `Authorization: Bearer <access_token>`。读接口使用 `limit`、`offset` 分页。数据名称在同一工程内唯一，重复上传相同内容返回同一批次 ID。

## 容量约束交接

审批通过后，`GET /api/runs/{id}/release/table-layout-walkthroughs?capacity=5` 生成本班次计划。
容量接受 0–500 的整数。容量为 0 时交接项为空，同时保留本批的需求摘要。下游可用返回的输入 SHA-256 定位源批次。

小棠活动组上传各教室手作课的摆位量。合成样本 `xiaotang-shared-workshop-T21.csv` 包含 180 份六个教室的布局，课型记录仅用于排程。值班员对模型结果审核后，由布置组取样实地复摆或复尺。

HDBSCAN 使用按拟合集稳健缩放的座数、桌跨、材料取用路程和供给占桌边比例，按互达距离形成层次树，再使用 excess of mass 提取稳定簇。每组保留实际代表布局，用组内第五近邻距离的分位数确定该家族适用半径。对留出布局评估到候选家族的最近距离与其半径之比，支持率用作发布门槛。拟合样本上限 360，评分覆盖整批。若输入太单一、样本太少或少于两个稳定簇，作业失败。

`capacity` 计一次走查。先核对独立于现有家族的布局，评分严重程度高的优先，并尽量轮换教室。留有名额时安排典型家族试摆，负责人结合活动实际进出与现场布置条件决定摆法。核对容量 0、5 时的任务量，以及常量数据的失败行为。

## 观测与算法

每行均需提供批次内唯一的 `id`。范围、参数默认值和错误由 `/api/workflow` 与 API 共同约束。

| 字段 | 输入范围 |
|---|---|
| `room` | 类别字符串 |
| `activity` | 类别字符串 |
| `seats_per_group` | 2–20 |
| `table_span_cm` | 40–600 |
| `materials_walk_m` | 0–50 |
| `supply_edge_ratio` | 0–1 |

调优字段为 `min_family_size`。可查阅 `backend/src/domain/algorithm.py` 中的拟合、指标和导出字段。`fixture.py` 固定模拟数据随机种子，作业保存输入哈希及算法参数。演示数据用于验证代码和交接流程，门槛为该模拟团队的验收设置。

## 源码

- `backend/src/domain/` 定义观测、算法、复核门槛和样本。
- `backend/src/routes/`、`schemas/`、`services/`、`models/` 分别处理 HTTP、数据结构、业务和查询。
- `backend/src/worker.py` 执行后台任务。PostgreSQL 保存队列和领取租约，Redis 加速唤醒并执行请求配额。
- `backend/migrations/` 保存数据库约束。角色、作业状态及审核枚举同时见 `backend/src/enums.py`。

本地开发使用 Python 3.11.2，容器构建时验证补丁版本。安装 `backend/requirements.txt` 并设置 `DATABASE_URL`、`REDIS_URL`、`JWT_SECRET` 后，在 `backend/` 执行 `uvicorn src.app:app` 及 `python -m src.worker`。也可以直接通过 Compose 验证完整工作流。

License: MIT
