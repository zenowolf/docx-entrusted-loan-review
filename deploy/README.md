# 部署说明

目标：一条命令装依赖、一张脚本建表、一条命令起服务；静态页挂在 nginx 子路径下，后端只监听本机。

## 1. 安装

Windows：

    powershell -ExecutionPolicy Bypass -File deploy\install.ps1

Linux / macOS：

    bash deploy/install.sh

脚本做三件事：建 `.venv`、装 `requirements.txt`（OCR 走本地 onnxruntime，不外发文件）、跑 `deploy/init_db.py` 建表并写入 14 关技能卡与默认设置。

## 2. 建表

数据库默认 SQLite，文件在 `$DOCX_DATA/docx.db`（未设置时为 `~/.docx-data/docx.db`）。

    python deploy/init_db.py          # 幂等，可重复执行
    python deploy/init_db.py --reset  # 不提供；删库请自行备份后删除文件

建表语句在 `deploy/schema.sql`，PostgreSQL 版本在 `deploy/schema.postgres.sql`。表清单与字段含义见 `docs/schema.md`。

## 3. 启动

    powershell -ExecutionPolicy Bypass -File deploy\start.ps1
    bash deploy/start.sh

环境变量见 `deploy/env.example`：`DOCX_HOST`、`DOCX_PORT`、`DOCX_DATA`、`DOCX_DB`、`DOCX_PYTHON`。

生产常驻用 systemd：`deploy/docx-api.service`（改 User / 路径后 `systemctl enable --now docx-api`）。

## 4. 反向代理

`deploy/nginx-docx.conf` 是子路径样例：静态页 `/docx/`，接口 `/docx-api/` → `127.0.0.1:8787`，带 50m 上传上限与 600s 超时。工作台根路径不受影响。

## 5. 自检

    curl http://127.0.0.1:8787/health
    # {"ok":true,...,"skills":14}

    python deploy/selftest.py        # 建案→上传→跑 14 关→查库计数

## 6. 旧数据迁移

旧版按目录存放案件（`cases/<id>/case.json`）：

    set DOCX_JSON_CASES=D:\path\to\cases
    python deploy/migrate_json.py

源文件复制到新目录，旧文件不动；重复执行只会覆盖同 id 记录。

## 7. 接口

    GET  /health
    GET  /cases                    GET  /cases/{id}
    POST /cases                    POST /cases/{id}/files?name=
    POST /cases/{id}/run           POST /cases/{id}/config
    POST /cases/{id}/adjudicate    GET  /cases/{id}/files/{fid}
    GET  /skills  POST /skills/{id}
    GET  /settings  POST /settings/rules|routing|harness
    GET  /models   POST /models/{id}
    GET  /audit?limit=

## 8. 安全边界

- 后端默认只听 `127.0.0.1`，对外只经 nginx；不要直接暴露端口。
- 模型 Key 只存引用名（如 `DSH_SECRET_DOCX_LLM_KEY`），不落库、不进前端。
- 上传文件与数据库都在 `DOCX_DATA` 下，备份这个目录即可。

## 存储层（v2：PostgreSQL）

运行时数据库为 PostgreSQL：`schema.postgres.sql` 建表，`init_db.py` 初始化，`migrate_sqlite.py` 迁移旧 SQLite 库。

- 连接串：环境变量 `DOCX_PGDSN`，或写在数据根下的 `.pgdsn`（不进仓库，不入库）
- 只回库名不回连接串：`/health` 的 `db` 字段只输出库名，避免口令进日志
- `schema.sql` 为 SQLite 旧版，仅归档，不再使用
