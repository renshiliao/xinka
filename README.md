# Xinka 信卡

> **Xinka: The Minimal Unit of Trustworthy Knowledge**
> 可信知识的最小单元——AI 时代的「信任」度量衡。

[![Status](https://img.shields.io/badge/status-early_draft-orange)](#)
[![License](https://img.shields.io/badge/license-Apache--2.0-green)](#)
[![Website](https://img.shields.io/badge/website-xinka.ai-blue)](https://xinka.ai)

**问得到，更信得过——每条答案带户口本。**

---

## Why · 为什么

AI 什么都能答，但答案**不敢信、不敢引、不敢用**：引用怕编造、数据怕幻觉、决策怕翻车。

大模型给的是答案的**流畅度**，Xinka 给的是答案的**可信度**。不是更会说，是**说了不算瞎说**。

## What · 什么是信卡

一张 **Xinka（信卡）** = 一条知识的「户口本」，六要素齐全：

| 要素 | 英文 | 含义 |
|---|---|---|
| **【源】** | Source | 结论从哪来——原始出处 URL，可点、可查、可回溯 |
| **【采】** | Collected | 何时采集——时间明标，时效一眼可判 |
| **【信】** | Trust | 多可信——已验证 / 实证型 / 待核验，置信度明码实价 |
| **【鲜】** | Freshness | 保鲜期——知识也有保质期，到期提醒复核 |
| **【位】** | Position | 藏在哪——树内坐标可查，知识成体系不成孤岛 |
| **【证】** | Verified | 怎么证的——三源互证，孤证不立 |

```text
一张信卡 = 源 + 采 + 信 + 鲜 + 位 + 证
```

## How · 和现有方案的区别

| 对比 | 他们给 | Xinka 给 |
|---|---|---|
| AI 对话产品 | 快、全、流畅 | 可验、可信、可溯 |
| 搜索引擎 | 链接一堆自己挑 | 已核验的结论 + 出处 |
| 百科 / 问答社区 | 人多说法杂 | 三源互证 + 置信度明标 |
| 媒体溯源（C2PA） | 媒体文件的出处 | **知识 / 文本结论的出处**（此格目前空着） |

**护城河**：抄袭者抄得走界面，抄不走为每条答案背的书。

## Roadmap · 路线

- [x] 概念定义（六要素模型）
- [x] 白皮书 v0.1（[中文版](whitepaper/XINKA_WHITEPAPER_ZH.md) · 在线版 [xinka.ai/whitepaper](https://xinka.ai/whitepaper/)）
- [x] schema 规范（[`schema/xinka-0.1.schema.json`](schema/xinka-0.1.schema.json)）
- [x] 免费校验器 CLI（[`tools/xinka_check.py`](tools/xinka_check.py)）
- [x] 校验器 Web 版（[xinka.ai/validate.html](https://xinka.ai/validate.html)·与 CLI 同源规则）
- [x] 参考实现与示例卡集（[`examples/`](examples/)·14 张示例卡+期望错误表）
- [x] v0.2：R9 源分级 + R10 引文绑定（[`schema/xinka-0.2.schema.json`](schema/xinka-0.2.schema.json)）——白皮书信任模型升四机制
- [x] v0.3：卡种枚举 `card_type`（知识/能力/排障/台账/心法）+ 能力卡「骨架句」/排障卡「症状词·判死法·修法」必填段 + `trust_level` 增实证型（empirical）档（[`schema/xinka-0.3.schema.json`](schema/xinka-0.3.schema.json)）——标准完善、版本结构演进，为将来做好准备
- [x] **信卡机读标准 v2.0.0**（[`docs/信卡标准-v2.0.0.md`](docs/信卡标准-v2.0.0.md)）——一库双记录形（卡记录 v1.0.0 形 + 实体正身卡记录，一实体一正身，按记录形分面判版）；基线 v1.0.0 逐节承袭：卡=目标+标签集，六卡类+对己卡组九类、验证精确码 R01–R09、来源三档（亲验|转述|待验）、凭证锚只存指针、归一化含零宽剥离、置信代谢（涨慢跌狠+半衰期）+ 幂等防尸变、MCP 四口契约；增量含开放卡类词表、结构块规格、兼容对照 v0.3→v1.0.0→v2.0.0 三列；机读 schema：[`schema/xinka-1.0.0.schema.json`](schema/xinka-1.0.0.schema.json)（2026-12-02 定稿；v1.0.0 基线 2026-11-27 冻结承袭，实测数据随正文）；配套对账件：[`docs/追平对账表-20261202.md`](docs/追平对账表-20261202.md)（v2 §7-9 指名：30 条候核登记＋三语料口径附注＋v1 §12 复跑映射）
- [x] 自动收录流水线（[`tools/xinka_pipeline.py`](tools/xinka_pipeline.py)·成卡/保鲜扫描/**指纹复检 reverify**）
- [x] MCP 插座（[`tools/xinka_mcp.py`](tools/xinka_mcp.py)）+ [接入页](https://xinka.ai/integrate.html)（提示词模板即贴即用）
- [ ] v1.0 正式化（版本语义冻结·变更流程·贡献者协议）——量柱到位后发布

## Changelog · 更新记录

- **2026-11-27**（[CHANGELOG-20261127.md](CHANGELOG-20261127.md)）：信卡机读标准 v1.0.0 发布（[`docs/信卡标准-v1.0.0.md`](docs/信卡标准-v1.0.0.md) 正文 + 机读 schema [`xinka-1.0.0.schema.json`](schema/xinka-1.0.0.schema.json)）+ 官网现役页面随站收录（首页改版 / 标准页含星轴备份律补节 / 开源专题 / 学生党介绍）。
- **2026-10-27**（[CHANGELOG-20261027.md](CHANGELOG-20261027.md)）：v0.3 标准完善（卡种枚举/卡种必填段/实证型信任档）+ 校验器与 Web 校验器同步 R11/R12 + 工具链（md2xinka 收方法段进机读孪生）+ 示例回归集更新（good 6/6 · bad 8/8）。
- **2026-10-06**（[CHANGELOG-20261006.md](CHANGELOG-20261006.md)）：17 项缺陷修复（校验器崩栈/时区/schema 上限、pipeline 写盘顺序/slug 碰撞、域名剥离 bug、MCP 误报、IRI 中文 URL）+ 示例回归集补齐（good 6/6 · bad 7/7）+ 四机制实证批次（R5 保鲜降级真跑 / R9 源分级落卡 / R10 引文绑定+指纹复检三态实弹 / 19 卡体验包·含维护系数新卡）。

## 使用说明（2026-10-06 补）

- **写卡双闸**：卡内容写盘前过 background_review（身份/隐私/注入/立场扫描），拦下即不入库——`tools/md2xinka.py` 与 `tools/xinka_pipeline.py run` 两处写盘面均已硬接
- **检索查询**：[`tools/xinka_query.py`](tools/xinka_query.py)——`search <词> <卡目录>` 按名/结论搜卡、`neighbors <编号>` 关联链、`stats` 保鲜概览（含过期催办）
- **引文绑定**：`bind_quote`（xinka_evidence.py·真网源逐字引文+sha256 指纹）；反爬源走内档快照绑定（`source_form=local-snapshot` 诚实标注）；改卡后重生成孪生会冲掉绑定，须重跑

## Validator · 校验器

零依赖（Python 3.8+ 真成立——tools 全件 3.8 兼容写法，patrol 含 3.9+ API 静态门；静态门拦形不拦全，运行下限以实跑为准），开箱即用：

```bash
python3 tools/xinka_check.py --example     # 输出一张示例信卡
python3 tools/xinka_check.py card.json     # 校验：通过 ✓ / 未过 ✗（R1-R12 规则）
```

规则（v0.3）：R1 六要素齐备（含值类型）· R2 时间合法（RFC 3339 带时区）且采集早于保鲜期 · R3 置信三档（verified / empirical / pending）· R4 已验证须≥3 独立源（实证型 empirical 凭一手实证+复现判死法成档，免三源互证）· R5 保鲜到期自动降级提示 · R6 校验时序 · R7 出处与坐标格式 · R8 独立性（三源同域名=转载互抄，拦下）· R9 源分级（verified 须含 ≥1 一手源）· R10 引文绑定（引文逐字出自源+sha256 正文指纹；empirical 档免绑）· R11 卡种必填枚举 `card_type`（knowledge/ability/troubleshoot/ledger/mind）· R12 卡种必填段（能力卡「骨架句」/排障卡「症状词·判死法·修法」，字段名已冻结，禁改名）。**R8 由 pipeline 预检与 MCP 执行（采集侧拦截），校验器（xinka_check.py / validate.html）不含 R8**；校验器执行 R1-R7+R9-R12 并内联 schema 上限（claim 4-500、引文 8-300、拒额外字段）。v0.1/v0.2 卡规则范围不变，但均须补 `card_type`（R11 版本闸，缺卡种一律报错）。

回归与口径对账（机器判红绿，一行全过）：`python3 tools/run_regression.py`——good/bad 夹具判官（错误码逐张机器对账 [`examples/expected_errors.json`](examples/expected_errors.json)，不是人眼）＋口径等价锁（单源 [`tools/limits_canonical.json`](tools/limits_canonical.json) == 校验器 == schema == docs 数字四处对账）。

## 进哪界用哪套（两界并存 · 无自动转换）

本仓与信卡库（[xinka-mcp](https://github.com/renshiliao/xinka-mcp)）分属两个形制世界，卡互拒是明规则不是 bug——**多世界并存、无自动转换**：

| 判界（看字段形） | 认哪套 | 进哪口 |
|---|---|---|
| `xinka_version`（0.1/0.2/0.3）+ `claim`/`source_url` 六要素 | 0.x 规则 R1–R12（[`schema/xinka-0.3.schema.json`](schema/xinka-0.3.schema.json)） | [`tools/xinka_check.py`](tools/xinka_check.py) / [validate.html](https://xinka.ai/validate.html) |
| `card_type` + `目标` + `标签集`（1.0.0 卡草稿） | 1.0.0 契约 R01–R09/ZOMBIE | 信卡库写卡/验证口（xinka-mcp 仓，契约单源=`contract.py`） |

- **怎么判界**：有 `xinka_version`+`claim` 走 0.x 界；有 `目标`+`标签集` 走 1.0.0 草稿界。互拒实测：v1.0.0 草稿交本仓校验器被 R1/R11 打回，0.x 卡交信卡库写口被 R01 系拒——两界各有各的判据，别混喂。
- **`xinka_compat` 是版本头分流键，不是互通键**：信卡库按分流表选记录形制（0.3→卡记录 v1.0.0），表外头拒修订/拒盖章；分流表现只认 0.3 一界，记录A 2.0.0 分流留后续（表可扩，行为随表走）。
- **机读 schema 件=导出产物（禁手抄）**：[`schema/xinka-1.0.0.schema.json`](schema/xinka-1.0.0.schema.json) 由契约单源 `contract.DRAFT_SCHEMA` 机械导出，导出脚本 [`tools/export_schema.py`](tools/export_schema.py)（跨仓复用壳，同源实现=信卡库侧 `src/xinka_mcp/export_schema.py`）：

  ```bash
  python3 tools/export_schema.py --write schema/xinka-1.0.0.schema.json   # 跨仓运行法：xinka-mcp 克隆到同级 ../xinka-mcp/ 后一步复跑
  python3 tools/export_schema.py --check schema/xinka-1.0.0.schema.json   # 与导出产物逐字节核
  ```

  三方等价锁进回归（schema 件==仓内规范副本==钉死 sha256，改一处不同步即红）：`python3 tests/test_schema_export_lock.py`；措辞回漂锁（机械导出句带命令/互通旧句零残留——带「互通」的行须带分流/互拒等实况限定）：`python3 tests/test_standard_wording.py`。

## Maintenance · 维护状态

**本仓库为规范存档性仓库（spec-archive），不设 SLA。** 声明如下：

- **冻结层**：schema 规范、白皮书、校验器、示例卡集维持存档状态，**不再新增功能**；schema 仅接受纯结构小版本（R 规则不动则不动）。
- **无服务承诺**：issue / PR 不保证响应时效（no SLA），欢迎讨论，但勿据此排期。
- **方向**：Xinka 的运行时实现与数据资产在闭源侧演进；本仓库只承载「信卡是什么」（结构与信任模型），不承载「谁在用它跑什么」。
- **不可逆**：已发布的 schema 许可永久、免版税——开放规范、闭源实现，两者不互斥（C2PA 同款法理）。

> 维护状态自 2026-10-05 起生效；如需恢复常规维护，另行公告。

## Get Involved · 参与

标准尚在早期草案（early draft），欢迎 issue 讨论。

## Website · 官网

🌐 [xinka.ai](https://xinka.ai) — 官网（阿里云 HK + Cloudflare）
📖 [xinka.ai/whitepaper](https://xinka.ai/whitepaper/) — 白皮书 v0.1
🔧 [xinka.ai/validate](https://xinka.ai/validate.html) — 在线校验器（纯前端）
💬 [xinka.ai/guestbook](https://xinka.ai/guestbook.html) — 留言板
✉ hi@xinka.ai — 联系邮箱

服务端代码（留言板 API/管理端）见 [`server/`](server/)。

---

**Created by Ren Shiliao（任世燎）· 2026**

_Xinka（信卡）= Xin（信 · trust）+ ka（卡 · card）——把「信任」做成 AI 时代的度量衡。_

## 自动收录流水线（2026-10-03 新增）
`tools/xinka_pipeline.py` — 采集→独立性预检(R8)→生成卡→过校验器(R1-R7)→入库登记 一键完成：

```bash
# 批量成卡（request.json 填 claim/sources/position）
python3 tools/xinka_pipeline.py run request.json --out cards/
# 保鲜期扫描（过期/临期清单——催办复核）
python3 tools/xinka_pipeline.py scan cards/
```

R8 独立性预检：verified 卡三源须跨 ≥2 个独立域名——三篇转载稿冒充三源直接拦下（防伪互证）。

**源注记键名**：`verification.sources` 条目里的 first-party 申报依据键名正案是 `note`（schema/校验器/pipeline/evidence 同刀）；旧键 `first_party_note` 是入料兼容别名——pipeline 入料接受并归一为 `note` 后出厂（禁静默丢；两键同现且不一致=显式报错），卡面只认 `note`，旧键落卡面按额外字段拦下。

**落盘语义（先到先得、冲突显式）**：目标卡文件按 O_EXCL 语义原子建目——先到者落盘，后到的并发写者拿显式冲突回执（`REJECTED(slug冲突)`），不会静默覆盖；索引追加走锁内读-改-写，并发双跑不互抹条目。写临时件与校验/双闸都在旁路临时件上做，过闸才建目。

**抓取边界（只抓公网）**：pipeline/evidence 的源抓取（含探活与快照）只走 http/https，且域名先解析验段——解析出环回/私网/链路本地/保留/组播/未指定地址一概拒（按 `ipaddress` 属性判，不按字面名单），内网地址抓不回正文、成不了引文 oracle。本口拦形不拦全：DNS 重绑（两次解析不一致）不在本口，重解析后连接的加固留给部署侧。

## MCP 插座（2026-10-03 新增）
`tools/xinka_mcp.py` — 标准 MCP 服务器（stdio·零依赖），任何支持 MCP 的 AI 客户端即插即用：

```json
{"command": "python3", "args": ["tools/xinka_mcp.py"]}
```

暴露三个工具：
| 工具 | 作用 |
|---|---|
| `xinka_make_card` | 断言+三源→信卡 JSON（单源自降 pending·同域名伪互证拒收） |
| `xinka_check_card` | 信卡→R1-R7+R8 独立性校验 |
| `xinka_freshness` | 扫卡目录→过期/临期清单 |

### 完整包 · mcp/（2026-11-01 新增）
`mcp/` — **60 张样例信卡**（`mcp/opensourced_cards.sample.jsonl`，亦见 `cards/`）。License: Apache-2.0。




## 提示词模板
`prompts/XINKA_AGENT_PROMPT.md` — 给任何 AI 的"户口本作业规程"（角色/五条铁律/JSON 模板/自检清单/边界），粘贴即用。
