# DocX 文鉴 · 委托贷款审单台

建案 → 上传源文件（PDF / 图片 / Excel / CSV）→ 本地 OCR 识别成字段 → 14 关规则审核 → 出结论；每条证据带文件、页码与原文，可点回原件核对。

![手机端案件详情](docs/img/mobile-case.png)

## 快速开始

    powershell -ExecutionPolicy Bypass -File deploy\install.ps1   # 建 venv、装依赖、建表
    powershell -ExecutionPolicy Bypass -File deploy\start.ps1     # 启动接口
    python deploy\selftest.py                                     # 自检：建案→上传→14 关

Linux / macOS 用 `bash deploy/install.sh`、`bash deploy/start.sh`。

## 目录

    index.html                  入口 = 工作台（左案件、中原件红框、右 14 关）
    wb.html                     工作台同源页（index.html 的副本，便于直接引用）
    审单后台.html app.css app.js 后台页：案件列表、建案、上传、结论、技能配置
    server/                     后端：app.py 路由、api.py 案件、api_ext.py 配置、rules.py 判定、extract.py 抽取、parse.py OCR/解析、store.py 数据层
    deploy/                     部署：schema.sql 建表、init_db.py 初始化、migrate_json.py 迁移、selftest.py 自检、install/start 脚本、nginx 与 systemd 样例
    docs/schema.md              数据表字典
    demo/                       旧版样本台（静态样本数据）
    sample/                     样本 CSV、sample-data.json 与可上传的测试件

## 14 关

S1 合同字段抽取与证据坐标 · S2 用款申请与提款计划 · S3 交易合同与发票 · S4 受托支付对象核验 · S5 发票查验 · S6 用途合规与禁泛词 · S7 金额与方向 · S8 日期与期限 · S9 交易对手与关联方 · S10 累计发放与限额 · S11 差异清单 · S12 结论与署名 · S13 抽检与自优化回写 · S14 例外与人工裁决包。

每关可在前台「技能配置」里启停，改完即时生效；阈值（累计发放上限、金额容差）同样在线可调。

## 数据

SQLite，默认 `<DOCX_DATA>/docx.db`，源文件在 `<DOCX_DATA>/files/<案件>/`。九张表：`cases`、`case_files`、`extractions`、`gate_results`、`skills`、`model_endpoints`、`adjudications`、`settings`、`audit`，字段与关系见 [docs/schema.md](docs/schema.md)。

旧版目录式案件用 `python deploy/migrate_json.py` 导入。

## 接口

    GET  /health                 GET  /cases            POST /cases
    GET  /cases/{id}             POST /cases/{id}/files?name=
    POST /cases/{id}/run         POST /cases/{id}/config
    POST /cases/{id}/adjudicate  GET  /cases/{id}/files/{fid}
    GET  /skills                 POST /skills/{id}
    GET  /settings               POST /settings/rules|routing|harness
    GET  /models                 POST /models/{id}
    GET  /audit?limit=

## 部署形态

接口只监听 `127.0.0.1`，前台静态页与 `/docx-api/` 反代挂在 nginx 子路径下，工作台根路径不受影响；样例见 `deploy/nginx-docx.conf`，常驻用 `deploy/docx-api.service`。

![桌面端案件详情](docs/img/desktop-case.png)

## 能力边界

- OCR 与解析在本地完成，源文件不出机器；识别质量取决于扫描清晰度。
- 规则引擎给出结论与差异，模型只做复核建议，署名与最终裁决由人完成。
- S5 发票真伪未接税务查验接口，只记发票号码并标「未核」。
- S13 无抽检样本时不触发回写，结果标 `na`，不伪造结论。

## 许可

MIT，见 [LICENSE](LICENSE)。样本与测试件均为虚构数据，机构名统一写「示例银行」。
