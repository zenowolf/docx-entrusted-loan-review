# 数据表字典

库：SQLite（默认，`$DOCX_DATA/docx.db`）或 PostgreSQL（`schema.postgres.sql`）。
建表脚本：`deploy/schema.sql`，初始化：`deploy/init_db.py`。

| 表 | 作用 | 主键 / 关键字段 |
| --- | --- | --- |
| `cases` | 案件主表，一次提款申请一条 | `id`；`status`（draft/uploaded/reviewed）、`verdict`（pass/warn/fail）、`config_json` |
| `case_files` | 案件源文件（合同、发票、流水） | `id`；`case_id`、`stored`（磁盘文件名）、`pages_json`（每页类型与字数） |
| `extractions` | OCR/解析抽到的字段与其证据坐标 | 自增；`case_id`、`field`、`value`/`text_value`、`file_id`、`page`、`quote` |
| `gate_results` | 14 关结果 | (`case_id`,`gate`)；`status`、`note`、`evidence_json` |
| `skills` | 14 关技能卡（启停、阈值、说明） | `id`=S1…S14；`enabled`、`config_json`、`card_md` |
| `model_endpoints` | 模型接口（地址、模型、Key 引用、温度、超时、重试） | `id`；`key_ref` 存变量名不存明文 |
| `adjudications` | 人工裁决台账 | 自增；`case_id`、`gate`、`decision`、`operator`、`reason` |
| `settings` | 全局设置（规则阈值、能力路由、Harness 接入） | `k`；值为 JSON |
| `audit` | 审计日志（建案、上传、跑批、改配置） | 自增；`ts`、`action`、`target`、`payload_json` |
| `schema_meta` | 版本标记 | `k` |

## 关系

    cases 1─n case_files
    cases 1─n extractions
    cases 1─n gate_results
    cases 1─n adjudications

外键均带 `ON DELETE CASCADE`，删案件即清子表；磁盘源文件由服务端同时删除。

## 校验

    python deploy/init_db.py
    python deploy/selftest.py

`selftest.py` 会打印 9 张表的行数，案件、文件、抽取、14 关四张表非零即算通过。
