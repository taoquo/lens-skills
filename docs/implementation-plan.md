# lens 实施规划：P0–P7 一次性实施方案（v0.15 → v0.17）

> **状态：已实施（v0.15 → v0.17），后续批次见 round 2026-12-12 与 round 2026-12-13。** 本文件是
> 规划，不是实施记录；实施结果记录在 `docs/verification.md` 的各 round 与 `CHANGELOG.md`。规划内的
> 改动在 `feat/v015-labels-contract` 上：v0.17 是 `8ef3e6a`，v0.18 是 round 2026-12-12 的修正批次，
> 已推送，`main` 未动。round 2026-12-12 处理了 round 2026-12-06k 留下的规则矛盾和附录 B 的机检项
> （B-08、B-12、B-36、B-37）；它没有关闭的项记在该 round 的 `Review findings` 与 `Not verified` 里。
> v0.18 把示例文件改名为 `lens-v018-chain-nvda`；本文件正文里的 `lens-v017-chain-nvda` 是规划时的写法。
>
> **怎么读。** 第 1 节是你的四个决定各自带来的后果；第 2 节是终态；第 3–11 节是规范本身
> （标签、状态卡、输出契约、研究日志、数据层、方法、链路、示例、上下文、校验器）；
> 第 12 节是任务表（可执行清单，M1/M2/M3 共 30 个任务）；第 13–16 节是发布节奏、工作量、风险、
> 以及需要你拍板的 8 个决定。附录 A 是 95 条审计缺陷的逐条处置，附录 B 是新示例的验收清单，
> 第 17 节是与仓库现有不变量的对照。
>
> **书写约定。** 已存在的文件用反引号；尚未存在的路径不加反引号（避免在实施前触发检查器的
> script-paths 规则）。旧标签一律用规范拼写引用。

---

## 1. 你的四个决定及其后果

| 决定 | 直接后果 | 牵动的 P | 代价 / 风险 |
|---|---|---|---|
| 研究日志默认开启 | 研究状态卡从"工作产物"升级为每次运行的记录（research-log/runs/<run_id>.json）；`calibration.jsonl` 由脚本从状态卡派生，不再手写；`review-and-calibration.md` 的"先问再创建"改为"默认创建、首次说明一句、可关闭" | P6、P2 | 每次运行多写一个 JSON；隐私边界必须写死（不存权重、成本、个人信息） |
| 抓取工具放本仓库 | 仓库身份从"纯文档"变为"文档 + 标准库工具层"（`scripts/`，不进 dist）；需要 feed registry、快照约定、许可与联系信息策略、测试与 CI 步骤 | P4、P2 | ToS 与再分发风险；引入网络代码意味着测试必须离线 |
| 标签体系重构为多维 | `scoring-standard.md` 重写；全仓约 400 处标签引用迁移（`hold/watch` 46 处、`monitor closely` 40、`evidence-gap` 38、`trim-review` 33、`add-candidate watch` 30、`exit-review` 19、`event watch` 18、`high-priority watch` 15，分布在 30 个文件）；链式约束从"标签上限"改为"维度边界"；校准按维度定义 outcome；输出校验器新增标签语法检查 | P1、P2、P6 | 迁移面广；旧日志与旧输出需要映射表才能读 |
| 示例改为"同一标的完整走一遍链路"的一套 | 七个独立案例删除，改为"一个状态卡 + 一份链路文档"（六个技能的签名表都在里面）；README 覆盖表六行指向同一案例；所有数字来自状态卡与计算脚本，builder 不再手敲 | P3、P2 | 需要一个可再分发的价格序列（或明确标注 illustrative）；旧 builder 的辅助函数要抽出 |

四个决定互相强化：日志默认开启让状态卡成为必产物，状态卡让多维标签可机检，多维标签让输出校验器
有结构可查，校验器让"示例必须合规"成为 CI 的一部分。抓取工具是唯一与前三个决定弱耦合的部分，
它可以独立开发（见 M2）。

---

## 2. 终态

### 2.1 目录

```text
lens/
├── <6 个技能>/SKILL.md · agents/openai.yaml · references/*.md     规则文本，全部改写
├── references/                                                    共享层（保持扁平，不分子目录）
│   ├── skill-contract.md            always-on  ≤ 8 KB   状态卡、输出档位、必填块
│   ├── scoring-standard.md          always-on  ≤ 12 KB  标签 v2、边界、裁决、链式约束
│   ├── data-discipline.md           always-on  ≤ 12 KB  时间戳、新鲜度、provenance、来源池、核心数字核对
│   ├── skill-routing.md             always-on  ≤ 12 KB  归属、触发、mode → 必需层/文件矩阵
│   ├── review-and-calibration.md    always-on  ≤ 8 KB   角色分离、发布前审查、红队
│   ├── calibration.md               按需              复核节奏、日志、校准 schema 2、衰减、错误归因
│   ├── consensus-record.md          按需              共识记录（从 data-discipline 移出）
│   ├── label-migration.md           按需              旧标签 → 新标签映射
│   ├── label-vocabulary.json         标签、domain read、保留词（检查器与 validate_output 共用）
│   ├── state-card.schema.json       状态卡 schema（机器可读）
│   ├── market-data-feeds.md         按市场分行的 feed registry（与 scripts/feeds.json 互为孪生）
│   └── 其余方法文件不变：implied-expectations、cost-of-capital、earnings-quality-screens、
│       capital-allocation-record、credit-and-cross-asset、base-rates、short-and-relative-value
├── scripts/                                                       标准库工具层（不进 dist）
│   ├── validate_skills.py · validate-skills.sh                    扩展
│   ├── check_consistency.py · check-consistency.sh                扩展
│   ├── build-skills.sh · render-examples.sh · stack_pages.py      不变
│   ├── pe_band_chart.py                                           扩展：price+eps+published_at、诊断
│   ├── validate_output.py          新增  状态卡 + 产出校验（约 35 项检查）
│   ├── lens_log.py                 新增  状态卡写入/校验、校准派生、到期清单、季度报告
│   ├── lens_data.py                新增  feeds / health / fetch / pit
│   ├── lens_calc.py                新增  纯函数：WACC、所需利差、g*、反向 DCF、价值驱动恒等式、带诊断
│   ├── feeds.json                  新增  feed registry（机器可读）
│   └── test.sh · test_*.py         新增  unittest（标准库），不联网
├── tools/examples/
│   ├── build_chain_case.py         新增  读状态卡 → HTML（Folio），不手敲数字
│   ├── folio_helpers.py            新增  从 build_examples_v09.py 抽出的 one_pager / table
│   └── README.md                   改写
├── examples/
│   ├── lens-v017-chain-nvda.html · .pdf · .png
│   └── data/chain-nvda-state.json · chain-nvda-band.csv · chain-nvda-calibration.jsonl
├── docs/
│   ├── implementation-plan.md（本文件）· 附录 A · 附录 B
│   ├── verification.md             追加 round；V 场景期望值改为新标签
│   └── valuation-band.md · .zh-CN.md   更新：时点拼接、诊断
├── research-log/                   gitignored；默认开启
└── data/snapshots/                 gitignored；抓取快照
```

### 2.2 三个不变量

1. **产出可解释。** 标签是状态卡的函数；状态卡通过 schema 校验；产出通过 validate_output。
2. **数字可追溯。** 每个决定性数字都能追溯到"来源池条目 + 计算脚本"；示例里没有一个手敲的数字。
3. **缺陷不回退。** 本次审计的每一条缺陷，要么被修，要么有一条检查器规则 / V 场景防止回退，
   要么在附录 A 里写明为什么不做。

---

## 3. 多维标签体系 v2

### 3.1 维度

| 维度 | 取值 | 有序 | 含义 |
|---|---|---|---|
| stance 立场 | `add-candidate` > `hold` > `trim-review` > `exit-review` > `avoid` | 是（多头侧） | 对"持有该标的"的立场 |
| conviction 确信度 | `high` > `medium` > `low` | 是 | 证据对结论的支持强度；吸收原 Confidence 字段 |
| evidence 证据等级 | `complete` > `partial` > `gap` | 是 | 结论所依赖的层与决定性数字的完备程度 |
| contingency 触发类型 | `standing` / `event-dated` | 否 | 结论是否在等待一个已定日期的事件 |
| short 空头表达（可选） | `short-candidate` | 否 | 仅在空头可行性记录齐备时出现 |

`stance ≤ X` 的含义：X 及其右侧的全部取值。例：`stance ≤ hold` = {hold, trim-review, exit-review, avoid}。

### 3.2 规范字符串与必填伴随字段

```text
<stance> · conviction <high|medium|low> · evidence <complete|partial|gap> · <standing|event-dated>[ · short-candidate]
```

同一行必须给出：`horizon <N>d`（日历日）、`review <YYYY-MM-DD>`、`binding constraint: <规则 ID 或测试>`。

示例：

```text
hold · conviction medium · evidence partial · standing | horizon 180d | review 2027-02-23 | binding constraint: CC-13 (valuation T2 Partial)
```

### 3.3 语法（硬约束，validate_output 逐条检查）

| ID | 规则 |
|---|---|
| G1 | `add-candidate` ⇒ conviction ≥ medium ∧ evidence ≠ gap |
| G2 | evidence = gap ⇒ conviction = low ∧ stance ≠ add-candidate；负向立场只有在缺口不在其依据里时才允许，否则 stance = hold |
| G3 | `short-candidate` ⇒ conviction ≥ medium ∧ evidence ≠ gap ∧ 空头可行性记录（借券、流通盘、拥挤度、有日期的催化）∧ stance ∈ {avoid, exit-review} |
| G4 | 从 hold 跨到 trim-review / exit-review / avoid 是 reclassification，不是"一步"；必须有 named kill condition 或 confirmed red flag |
| G5 | "一步"只指同一维度上的相邻一格；跨维度不可比 |
| G6 | contingency = event-dated ⇒ 标签行给出事件与日期；review 日期 = 事件日或其后第一个交易日；事件前 stance 为 provisional |
| G7 | 每个输出一个标签；多技能运行也只有一个 |

### 3.4 边界（caps）

- 边界是某一维度上的上限：`stance ≤ X`、`conviction ≤ Y`、`evidence ≤ Z`、`stance ≠ add-candidate`、`contingency = event-dated`。
- 上游层只能**增加**边界，不能移除；每个维度取最紧的边界；不平均、不抵消。
- stance 上的边界不改变 conviction，反之亦然。
- **缺失的上游层是 `Unavailable`，不是 neutral。** 它贡献 `evidence = gap`，并经 G2 压低 conviction。
  （这条统一了 `scoring-standard.md:214` 与 `skill-routing.md:67` 的冲突，取后者。）

### 3.5 链式约束（重写为边界；CC-01…CC-20 为现有 20 行，CC-21 从裁决散文中提升）

| ID | 上游条件 | 边界 |
|---|---|---|
| CC-01 | Regime 为 fragile / de-risking，或出现急性融资 / 汇率压力 | 对高 beta、长久期、杠杆、低流动性、拥挤标的：`stance ≤ hold`、`conviction ≤ low`；除非有已定日期且有来源的个股反向催化 |
| CC-02 | Regime 宽松但拥挤 | `add-candidate` 必须有估值或价格门槛，不得以动量为理由 |
| CC-03 | 行业结构性受困或供给过剩 | `stance ≤ hold`（就行业暴露而言）；更强立场必须依赖独立于行业趋势的公司证据 |
| CC-04 | 公司估值相对公允价值区间偏贵 | `stance ≠ add-candidate`；用 hold 或 trim-review |
| CC-05 | 催化剂已充分定价、拥挤，或隐含波动要求过高 | 不得以该催化剂支持 `add-candidate`；`contingency = event-dated` |
| CC-06 | 组合已高集中持有同一风险驱动 | 同一簇的新标的 `stance ≠ add-candidate`；写明重叠；`conviction ≤ low` 或 `evidence = gap` |
| CC-07 | 任一必需层为 gap | `evidence = gap`；建设性立场 `conviction = low`；点名缺失证据 |
| CC-08 | 期限、契约测试或现金跑道限制落在 horizon 内 | `conviction ≤ low`，直到融资路径有来源 |
| CC-09 | 信用走弱而股价持平 | 记为红旗；`conviction ≤ medium`；点名背离 |
| CC-10 | 给出概率但没有参照类 | 用方向性语言替代数字；`conviction ≤ medium` |
| CC-11 | 隐含预期 demanding 或 priced for perfection | 估值不得支持 `add-candidate`；写明价格所要求的具体假设 |
| CC-12 | 四检验中 Full ≤ 2 | 估值层 `evidence = partial`；估值不能抬高 stance；点名未运行的检验 |
| CC-13 | 利率调整检验（T2）为 Partial 或 Missing | 估值层 `evidence = partial`；低倍数表述只能是 history-relative only；估值水平不得作为 `add-candidate` 或 `trim-review` 的理由 |
| CC-14 | 低倍数建立在未验证或峰值周期盈利上 | 不得使用 cheap；估值不得抬高 stance |
| CC-15 | 盈利质量出现 ≥ 4 项 breach | 基本面理由下 `stance ≤ hold`，直到质量问题解决 |
| CC-16 | 盈利质量可疑且隐含预期 demanding | `stance = avoid` |
| CC-17 | 资本配置为 value-leaking | `stance ≠ add-candidate`；估值中应用写明的质量折价并点名产生该读数的 screen |
| CC-18 | 资本配置为 destructive | `stance ≤ hold`；估值锚改为无增长或重置成本口径；不得假设再投资溢价 |
| CC-19 | 指引命中率低于 `capital-allocation-record.md` 的阈值 | 任何使用管理层指引的预测必须按公司自身历史命中率重建；`conviction ≤ medium` |
| CC-20 | 再投资率高、ROIIC < WACC、且隐含预期 demanding | `stance = avoid` |
| CC-21 | 标签依赖 assumed 的上游层 | `conviction ≤ low`；引用 provenance |

### 3.6 domain read → 效果（原 Label Layering 表重写；domain read 不是标签）

| 层 | domain read | 效果（边界） |
|---|---|---|
| Market regime | risk-on recovery / balanced / volatile bottoming / late-cycle melt-up risk / fragile / de-risking | 不是标签。fragile / de-risking ⇒ CC-01；easy but crowded ⇒ CC-02；其余无边界 |
| Sector | improving / resilient / cyclical recovery / late-cycle / crowded / pressured / structurally challenged | improving、resilient、cyclical recovery：无边界（可支持，但自身不能把 stance 抬到 hold 以上）；late-cycle：对周期敏感标的 `conviction ≤ medium`；crowded：`stance ≠ add-candidate`，除非有价格门槛；pressured：`stance ≤ hold`；structurally challenged：CC-03 |
| Company | Rating A/B/C/D；attractive / reasonable / rich | A/B + attractive：可支持 `add-candidate`（仍受其他边界约束）；reasonable：无边界；rich：CC-04；C：`stance ≤ hold`；D：`stance = avoid`（资产负债表、治理或结构失败） |
| Valuation | undemanding / reasonable / demanding / priced for perfection / not solvable | undemanding：可支持 `add-candidate`（质量与证据门槛须同时通过）；reasonable：无边界；demanding：估值不能抬高 stance；priced for perfection：CC-11；not solvable：估值层 `evidence = gap`，估值不能作为任何行动立场的理由 |
| Earnings quality | Clean / Watch / Suspected quality problem / Quality failure | Clean：无边界；Watch：`conviction ≤ medium`，且隐含预期 demanding 时 `stance ≠ add-candidate`；Suspected quality problem：`stance ≤ hold`；Quality failure：`stance = avoid`，或证据不足时 `hold · gap` |
| Capital allocation | `disciplined` / `adequate` / `value-leaking` / `destructive` | disciplined：无边界；adequate：再投资按 WACC 计，且对依赖管理层计划的预测 `conviction ≤ medium`；value-leaking：CC-17；destructive：CC-18 |
| Catalyst | Hard / Soft / Narrative / Noise / Priority | priority hard：可支持 `add-candidate`；soft：`contingency = event-dated`；narrative：`conviction ≤ low`；noise：不构成任何理由 |
| Post-event | strengthened / neutral / delayed / impaired / broken / crowded unwind / inconclusive | strengthened：conviction 升一档（不越过边界）；neutral：不变；delayed：不变且 `contingency = event-dated`；impaired、crowded unwind：`stance ≤ trim-review`；broken：`stance ≤ exit-review`；inconclusive：`evidence = partial` |
| Portfolio | risk-concentrated / balanced | 不是名称级标签。risk-concentrated ⇒ 至少一个名称 `stance ≤ trim-review`（或 exit-review）并点名驱动；balanced：无边界 |
| Trade plan | tradable setup / conditional setup / risk too high | tradable setup ⇒ 上游 stance = `add-candidate`，否则 conditional setup；risk too high ⇒ `stance = avoid` |
| Short / relative value | short candidate / short watch / crowded short / not shortable / avoid only | short candidate ⇒ stance ∈ {avoid, exit-review} 且附 `short-candidate`（G3）；其余 ⇒ stance = avoid，不附 `short-candidate` |

### 3.7 裁决

- 最终标签点名 binding constraint：设定某个维度上限的 CC 行、红旗或证据缺口。没有 binding constraint 的标签不完整。
- 层间方向冲突：取更紧的边界。不平均分数、不折中、不默认中间值。
- `hold` 是实质读数：必须写清什么仍完好、缺什么、哪一个有日期的证据会改变标签。
- 最强支持与 binding constraint 无法在现有证据上调和：`evidence = gap`，点名缺失输入。
- 不得因为"下行已在价格中"而升级，除非 implied-expectations 支持该主张。

### 3.8 红队触发（替换"强于 hold/watch"）

`stance ≠ hold` ∨ `contingency = event-dated` ∨ 出现 `short-candidate`。

### 3.9 论文衰减（thesis decay）

| 情形 | 动作 |
|---|---|
| review 到期未复核 | conviction 降一档 |
| downgrade 触发器触发 | 按触发器方向：stance 降一步（hold → 负向需满足 G4），或 conviction 降一档 |
| 证据缺口未闭合 | evidence 不升级 |
| 超过 horizon 未更新 | 日志中该条目标记 `expired`；再次输出前必须重跑 |

### 3.10 校准（按维度定义 outcome；calibration schema 2）

| 维度 | outcome 定义 |
|---|---|
| stance | 方向性立场（add-candidate / trim-review / exit-review / avoid / short-candidate）：在该标签自己的 horizon 内、相对基准的超额收益符号与预先声明的阈值比较 → right / wrong / mixed / no_move。`hold`：过程结果（触发器是否触发、binding constraint 是否解除、缺口是否闭合） |
| conviction | 跨期命中率必须单调（high ≥ medium ≥ low）；单条记录只存 `conviction_at_call` |
| evidence | 命中率单调 + 缺口闭合率（gap → complete 的比例与耗时） |
| contingency | 等待的事件是否兑现、是否改变了 stance |

schema 2 的变化：`label` 改为对象 `{stance, conviction, evidence, contingency, short}`；`horizon_days` 必填；
新增 `outcome_by: {stance, conviction, evidence, contingency}`；原 `outcome` 字段保留为 stance 的结果；
`error_source`（13 类）、`decay_action`、`rule_change` 不变。schema 1 的旧行仍可读（用 3.11 的映射）。

### 3.11 旧 → 新映射（写入 references/label-migration.md）

| 旧标签 | 新标签 |
|---|---|
| `high-priority watch` | `add-candidate · conviction high · …` |
| `add-candidate watch` | `add-candidate · conviction medium · …` |
| `hold/watch` | `hold · …` |
| `monitor closely` | 任意 stance · `conviction low` · …（"封顶 monitor closely" = `conviction ≤ low`；由 G1 自动排除 `add-candidate`） |
| `event watch` | `hold · … · event-dated` |
| `trim-review` / `exit-review` / `avoid` | 不变（stance 同名） |
| `evidence-gap` | 任意 stance · `conviction low` · evidence 取值 `gap` |
| `short candidate`（domain read） | stance ∈ {avoid, exit-review} + `short-candidate` |

迁移期规则：v0.15 起输出只接受新标签；旧日志、旧示例、旧 CHANGELOG 条目通过映射表阅读；
检查器把旧标签在规则文件里的出现视为漂移（CHANGELOG、docs/verification.md 与 label-migration.md 除外）。

### 3.12 被替换的术语

| 旧术语 | 新术语 |
|---|---|
| action label / action-style label（未定义） | **action stance**：stance ∈ {add-candidate, trim-review, exit-review, avoid} 或 `short-candidate`；`hold` 是唯一的非行动立场 |
| Label Ladder（两条阶梯） | **stance scale**（一条）+ conviction / evidence 各自的有序格 |
| Confidence（输出字段） | **conviction**（Confidence And Limits 块保留，只解释 conviction 的上限来源） |

---

## 4. 输出契约

### 4.1 研究状态卡（JSON；references/state-card.schema.json）

```json
{
  "schema": 1,
  "run_id": "2026-11-24-NVDA-full",
  "question": "…",
  "as_of": "2026-11-24",
  "mode": "full",
  "profile": "condensed",
  "layers": {
    "regime":     {"status": "complete", "read": "fragile / de-risking", "conviction": "medium",
                   "as_of": "2026-11-19", "provenance": "this-run", "source_ids": ["S1", "S2"],
                   "bounds": ["stance<=hold", "conviction<=low"], "notes": ""},
    "sector":     {"status": "complete", "…": "…"},
    "company":    {"status": "complete", "…": "…"},
    "valuation":  {"status": "partial",  "…": "…"},
    "catalyst":   {"status": "complete", "…": "…"},
    "portfolio":  {"status": "complete", "…": "…"},
    "trade_plan": {"status": "skipped",  "…": "…"}
  },
  "label": {"stance": "hold", "conviction": "medium", "evidence": "partial", "contingency": "standing",
            "short": null, "horizon_days": 180, "review_due": "2027-02-23",
            "binding_constraint": "CC-13"},
  "bounds": [{"rule": "CC-13", "bound": "evidence<=partial", "from_layer": "valuation"}],
  "source_pool": [{"id": "S1", "tier": "Tier 1", "publisher": "NVIDIA", "title": "Q3 FY27 results",
                   "as_of": "2026-10-25", "published_at": "2026-11-17",
                   "retrieved_at": "2026-11-24T09:30:00-05:00", "locator": "…",
                   "used_in": ["company.quality", "valuation.T3"]}],
  "core_figures": [{"figure": "TTM diluted EPS", "value": 9.31, "unit": "USD/share",
                    "period": "TTM to 2026-10-25", "source_ids": ["S2"],
                    "cross_check": "…", "treatment": "Use", "provenance": "reported"}],
  "freshness": [{"data": "TTM EPS", "value": "$9.31", "as_of": "2026-10-25", "published_at": "2026-11-17",
                 "retrieved_at": "2026-11-24T09:30:00-05:00", "source_id": "S2",
                 "freshness": "Fresh", "provenance": "reported"}],
  "triggers": [{"metric": "…", "threshold": "…", "window": "…", "direction": "downgrade",
                "tests": "valuation.T2"}],
  "open_questions": ["…"],
  "review": {"verdict": "PASS", "blocking": [], "red_team": {"ran": true, "opposing_case": "…", "answer": "…"}}
}
```

| 字段 | 规则 |
|---|---|
| `layers.*.status` | `complete` / `partial` / `gap` / `skipped`（模式不要求）。未研究的层不是 `Unavailable` 的字符串，而是 `status: gap` + `read: null` |
| `layers.*.provenance` | `this-run` / `prior-lens-output` / `user-provided` / `assumed` |
| `layers.*.bounds` | 该层贡献的边界；必须能在 `bounds` 里找到对应条目 |
| `label` | 3.1–3.3 的词汇与语法；`horizon_days`、`review_due`、`binding_constraint` 必填 |
| `source_pool[].id` | 稳定 ID（S1、S2…）；正文引用必须可解析；条目必须有 tier、as_of、retrieved_at、locator |
| `core_figures[].treatment` | `Use` / `Use with caveat` / `Proxy only` / `Exclude`（现有枚举） |
| `core_figures[].provenance` | 4.3 的 provenance 轴 |
| `triggers` | 2–4 条；字段：metric、threshold、window、direction（upgrade / downgrade / exit-review）、tests |
| `review` | 发布前审查的结论与红队记录；红队记录在 3.8 的触发条件成立时必填 |

状态卡在第一层开始前创建；下游层只能收紧，不能放松；它是日志条目本身（见第 5 节），不是第 7 个必填输出块。

### 4.2 输出档位

| 档位 | 何时用 | 必含 |
|---|---|---|
| `full` | full / event / portfolio 模式默认 | 该技能 SKILL.md 的完整模板 + 六个必填块 |
| `condensed` | quick 模式默认；用户可指定 | 标签行（含五个维度、horizon、review、binding constraint）；层读数表（每层 read / status / provenance / bounds）；四检验表（涉及估值时：每检验 verdict + Full/Partial/Missing）；WACC 组件行（T3 ≠ Missing 时：Rf 及日期、ERP 家族及日期、β 及来源、债务成本、税率、权重）；分母评级与 bridge 摘要（分母 ≠ Clean 时）；breach 计数与明细；核心数字核对表（含 Cross-check 与 Treatment）；来源池（ID / 层级 / 定位符 / Used in）；2–4 条触发器；六个必填块 |

### 4.3 provenance 轴（与五个新鲜度等级正交）

`reported` / `vendor-derived` / `derived` / `estimated` / `illustrative`

- `illustrative` ⇒ 该行新鲜度只能是 `Unavailable` 或 `Undated`（不得为 `Fresh` / `Lagged`），且产出顶部必须有 illustrative 横幅。
- `estimated` ⇒ 必须写明估计方法与输入。
- 这一轴解决"插值合成序列被标成 `Lagged`、读起来像真实但延迟的记录"的问题。

### 4.4 validate_output 检查清单（scripts/validate_output.py）

输入：状态卡 JSON + 产出文本（Markdown 或 HTML，标准库 `html.parser`）。语义检查跑在 JSON 上，
产出文本只做"必填块与必填字符串是否存在"的检查。

| 组 | ID | 检查 |
|---|---|---|
| 结构 | STR-1 | 六个必填块存在且顺序正确 |
| | STR-2 | 免责声明逐字一致 |
| | STR-3 | 使用 0–3 评分卡时存在 Score Summary（或该技能允许的替代表） |
| | STR-4 | profile = condensed 时，4.2 的必含项齐全 |
| | STR-5 | 开头总结块：标签行在前，其后 3–6 句正文，句中不出现规则、检验或筛子编号 |
| | STR-6 | 封闭词表术语与规则编号首次在正文出现时，紧跟一个读者语言的括号解释 |
| | STR-7 | 卡片的核心数字、时效行或来源池超过 12 条时，正文每张审计表至多 12 行并点名 `.audit` 附件；给出 `--companion` 时，附件的表不少于卡片的行数 |
| | STR-8 | 表格、代码、图表与导航之外的正文不超过 3,000 个英文词或 7,000 个中文字符 |
| 标签 | L1 | 四个维度与 short 的取值在词汇表内 |
| | L2 | G1–G7 逐条成立 |
| | L3 | binding_constraint 非空且可解析到 CC 行、红旗或证据缺口 |
| | L4 | `bounds` 的每一条都被标签满足（逐维度取最紧） |
| | L5 | 标签的 evidence = 标签所依赖的各层 status 中最弱的一个 |
| | L6 | review_due ≥ as_of；event-dated 时 = 事件日或其后的第一个交易日 |
| | L7 | horizon_days 为正整数 |
| | L8 | 3.8 触发时 `review.red_team.ran = true` 且 opposing_case / answer 非空 |
| 证据 | E1 | core_figures 的每一项至少有一个 source_id |
| | E2 | 正文引用的每个 source ID 在来源池中存在 |
| | E3 | 来源池每条有 tier、as_of、retrieved_at、locator |
| | E4 | 决定性主张有 Tier 1/2 来源，或被标为 estimate / opinion |
| | E5 | 来源池无重复（同一 locator，或同一 publisher + title + as_of） |
| | E6 | 新鲜度取值在五个等级的枚举内 |
| | E7 | provenance 取值在 4.3 的枚举内 |
| | E8 | `illustrative` 行不携带 `Fresh` / `Lagged`，且产出有横幅 |
| 数据 | D1 | freshness 每行有三个时间戳 |
| | D2 | 核心数字核对表有 Cross-check 与 Treatment 列 |
| | D3 | Treatment 在枚举内 |
| | D4 | 共识数字有 consensus_date 与 contributors |
| | D5 | 交叉核对值与主值相差 5 倍以上时报警（数量级异常） |
| 触发器 | T1 | 2–4 条 |
| | T2 | 每条有 metric、threshold、window、direction、tests |
| | T3 | 至少一条的 tests 指向 binding_constraint |
| | T4 | direction 在枚举内 |
| 估值 | V1 | 每个检验的状态在 Full / Partial / Missing 内 |
| | V2 | 汇总结论与 Full 检验数一致（4 → 五种读数之一；3 → 五种读数之一且 `conviction ≤ medium`；2 → partial 且估值不能作为行动立场的理由；≤ 1 → not solvable 且估值层 `evidence = gap`） |
| | V3 | T3 ≠ Missing ⇒ 有 WACC 组件表（Rf 及日期、ERP 家族及日期、β 及来源、债务成本、税率、权重） |
| | V4 | T2 = Full ⇒ 有同币种真实利率序列（≥ 250 个观测）且 g 有依据 |
| | V5 | 出现 cheap ⇒ 盈利质量门槛通过且分母评级为 Clean 或 Watch |
| | V6 | 分母评级存在且在枚举内 |
| | V7 | 分母评级为 Watch ⇒ 有 bridge 摘要与归一化倍数 |
| | V8 | T1 = Full ⇒ 有带诊断（有效样本量、单段钉住标记、EPS/PE 分解） |
| 链路 | C1 | mode 已声明 |
| | C2 | 模式要求的每一层在状态卡中存在 |
| | C3 | 必需层为 gap ⇒ evidence = gap |
| | C4 | portfolio 读数为 risk-concentrated ⇒ 至少一个名称 stance ≤ trim-review |
| | C5 | trade_plan 读数为 tradable setup ⇒ 上游 stance = add-candidate |

退出码：0 通过；1 有失败项（逐条打印 `FAIL [ID] message`）；2 输入不可解析。

---

## 5. 研究日志（默认开启）

| 项 | 设计 |
|---|---|
| 目录 | `research-log/`（继续 gitignored）。`runs/<run_id>.json` 是状态卡；`calibration.jsonl` 是派生行；`disabled` 是关闭开关 |
| 写入时机 | 每次产出标签的运行在给出输出前写入状态卡。首次创建目录时，在输出里用一句话说明；用户说"这次不记"则跳过该次；存在 `research-log/disabled` 则全部跳过 |
| 记录即状态卡 | 不再维护 `research-log/equity/TICKER.md` 这类叙述文件。需要人读时用 `lens_log.py render <run_id>` 生成 Markdown 视图。单一事实来源是 JSON |
| 隐私边界 | 只存：标的代码、日期、问题、模式、层读数、标签、边界、触发器、来源池、核心数字、组合层的聚合暴露（前三大权重、簇数量）。**不存**权重明细、成本基础、账户、个人信息 |
| 校准派生 | `lens_log.py append <run_id>` 从状态卡生成 calibration 行；`lens_log.py close <run_id> --outcome …` 追加状态变更行（append-only）；`lens_log.py due` 列出到期复核；`lens_log.py report --quarter 2026Q4` 生成季度报告（命中率按维度、错误归因、门槛表现、规则变更提案） |
| 复核节奏 | `review_due` 到期后，同一标的的下一次运行先读未结条目并应用 3.9 的衰减 |
| 删除 | `research-log/README.md`（由 `lens_log.py init` 生成）写明 `rm -rf research-log/` 即可清除 |

---

## 6. 数据层

### 6.1 单一 feed registry

`references/market-data-feeds.md` 重写为按市场分行的目录（美股 / 港股 / A 股 / 全球宏观），
scripts/feeds.json 是机器可读孪生，检查器保证两者一致。列：

`feed_id` | 市场 | 端点 | 携带 | 层级 | 鉴权 | 限流 | 许可 | 陷阱 | 最近核实 | 状态

新增 feed 分类 **Documented public API（稳定契约）**，与现有的 **Undocumented vendor endpoint** 区分；
现有文件开头的"公开、无鉴权、无文档"只对 vendor 行成立。

v0.16 候选（全部由 health 检查核实后才标 `verified`；本表不预先断言任何端点可用）：

| feed_id | 覆盖 | 候选端点 | 鉴权 | 备注 |
|---|---|---|---|---|
| sec-companyfacts / companyconcept / frames | 美股 | data.sec.gov XBRL API | 需要带联系信息的 User-Agent | Tier 1；10 req/s |
| sec-submissions | 美股 | data.sec.gov submissions | 同上 | 申报索引：filingDate、acceptanceDateTime、primaryDocument |
| sec-fulltext | 美股 | EDGAR 全文检索接口 | 同上 | UI 后端，标 `unstable` |
| treasury-real-yield / treasury-nominal-yield | 美国利率 | Treasury 每日收益率曲线 CSV | 无 | Tier 1 |
| fred-series | 美国 / 全球宏观 | FRED `fredgraph.csv?id=<SERIES>` | 无 | 候选序列：DGS10、DFII10、T10YIE、BAMLH0A0HYM2、BAMLC0A0CM、VIXCLS、SOFR、RRPONTSYD、WALCL、NFCI、DEXCHUS；期限溢价序列待核实 |
| cboe-vix-history | 美股波动率 | CBOE VIX_History.csv | 无 | Tier 2 |
| hkma-api | 港元利率 | HKMA 公开 API | 无 | Tier 1 |
| hkex-buyback / hkex-short-turnover | 港股 | HKEX 每日报表 | 无 | 初始 `manual` |
| cninfo-announcements | A 股 | 巨潮公告查询 | 无 | 许可不明，初始 `disabled` |
| vendor-*（腾讯 / 东财 / 新浪） | A 股 / 港股 / 美股行情 | 现有目录中的端点 | 无 | Tier 3；未文档化；**默认禁用**，仅本地快照，不得提交 |
| price-*（需自带密钥的行情源） | 各市场 | 用户自备 | API key（环境变量） | 密钥由用户提供；工具不内置任何密钥 |

### 6.2 市场 × 方法可用性矩阵（写入 market-data-feeds.md；封顶在运行前已知）

| 方法 | 美股 | 港股 | A 股 | 不可得时 |
|---|---|---|---|---|
| T1 自身历史带 | 可（价格 + 申报） | 可 | 可 | — |
| T2 利率调整 | 可（TIPS） | 无真实利率曲线 | 无真实利率曲线 | `T2-Substitute`（名义对名义、通胀口径一致）或 Missing；只能 history-relative |
| T3 隐含要求 | 可 | 可 | 可 | 无 WACC 组件 ⇒ not solvable |
| T4 横截面 | 可（frames） | 昂贵（PDF） | 昂贵（PDF） | Missing |
| 共识记录 | 供应商 | 供应商 | 研报接口 | 远期倍数不得承载结论 |
| 空头可行性 | 部分（无借券） | 部分（无借券） | 部分（融券） | `avoid only` |
| 期权隐含波动 | 部分 | 部分 | 部分 | 只能定性描述定价 |
| 回购时点 | 可（10-Q 表） | 可（HKEX 日报） | 可（进展公告） | — |

**T2-Substitute**：名义盈利收益率 − 同币种名义国债收益率 − 名义预期增长；通胀口径必须一致；
状态记为 `Substitute`；它可以支持 hold，但不能单独抬高 stance（与 Partial 同等对待）。

### 6.3 scripts/lens_data.py

| 子命令 | 作用 |
|---|---|
| `feeds` | 列出 registry（按市场 / 状态过滤） |
| `health` | 逐个检查已启用 feed，更新"最近核实"，写 data/feeds-health.json |
| `fetch <feed_id> [--param …]` | 抓取并落盘快照，返回 payload envelope |
| `pit` | 时点拼接（6.4） |
| 全局 `--offline` | 只读快照，不联网 |

约束：

- 仅标准库；下载与解析分离：下载内容只落盘，不执行；解析器只读 JSON / CSV。
- 每个 payload 带 envelope：`fetched_at`（含时区）、`as_of`、`error`、`missing`、`not_retrieved`（含原因）、
  `pointer`、`periods`、`source`，另加 `feed_id`、`url`（脱敏）、`sha256`、`licence`。
- 有界重试（指数退避，最多 3 次）；按 host 限流；JSON 走 stdout，诊断走 stderr。
- 失败字段绝不以估计值填充；没有 `fetched_at` 的 payload 视为 `Undated`。
- 退出码：0 成功；2 用法错误；3 抓取失败（仍写出带 `error` 的 envelope）；4 响应无法识别；5 feed 被禁用或许可不允许。
- 联系信息：`LENS_CONTACT` 环境变量供 SEC User-Agent 使用；未设置时拒绝请求 SEC 并提示用户自行设置。
  工具与仓库不内置任何姓名、邮箱或密钥。
- 快照写入 `data/snapshots/`（加入 `.gitignore`）；测试用 fixture，不联网；读取快照的 Python 以 `-I` 运行。

### 6.4 时点拼接（`lens_data.py pit`）

输入：CIK、价格序列（date, close）、概念标签列表、`as_of`。

对每个价格日 d：

1. 已知事实 = `filed` ≤ d 的全部 fact（companyfacts 的 `units.*[].filed`）。
2. 流量概念（净利润等）：由 YTD 事实还原单季（Q = YTD(期末) − YTD(上一期末)，同一财年；Q1 的 YTD 即单季）；
   TTM = `filed` ≤ d 的最近四个不重叠单季之和；不足四季 ⇒ `missing`。
3. 股数：优先 `dei:EntityCommonStockSharesOutstanding`（封面页时点数，用于市值）；
   `WeightedAverageNumberOfDilutedSharesOutstanding` 只用于 EPS 口径。修正现有 playbook 把两者混用的问题。
4. PE = price × shares / TTM 净利润（或 price / TTM 稀释 EPS）。
5. 输出：date、price、ttm_ni、shares、pe、known_at（所用事实中最大的 `filed`）、fact_ids、basis。

测试：同一期间的后续重述不得改变更早日期的结果；YTD 还原；季度不足；股数回退。

### 6.5 scripts/pe_band_chart.py 扩展

- `--input` 接受 `date,pe`（向后兼容）或 `date,price,ttm_eps,published_at`（自行计算 PE，要求 `published_at ≤ date`）。
- `--diagnostics <json>`：有效样本量、单段钉住区间（某一分位连续恒定的最长区间）、带宽分位、EPS/PE 分解。
- `--normalized-input`：归一化盈利上的第二条带（分母评级为 Watch 时必需）。

### 6.6 scripts/lens_calc.py（纯函数 + CLI，全部有单测）

| 函数 | 作用 |
|---|---|
| `ttm_bridge` | 报告口径 → 归一化口径的逐行 bridge，并标记三项调整检验 |
| `wacc_build` | 由 Rf、ERP、β、债务成本、税率、权重构建 low / base / high 与组件表；每个组件必须带来源标签 |
| `required_spread` / `breakeven_g` | 所需利差 β·ERP − g_real；反解盈亏平衡实际增长 g* |
| `g_bounds` | g 的上界：≤ 再投资率 × ROIIC；永续口径 ≤ 长期实际 GDP 增速 |
| `reverse_dcf` | 隐含 NOPAT CAGR；附 `growth_value_share`、`no_growth_ev` |
| `value_driver_pe` | P/E = (1 − g/ROIC)/(r − g)，带可行性检验：g < r 且 g ≤ 再投资率 × ROIIC；不可行时返回 `not solvable`；ROIC < r 时返回最高可辩护 P/E = 1/r |
| `rolling_band` | 滚动分位带 + 诊断（有效样本量、钉住区间、带宽分位） |
| `eps_pe_decomposition` | log 价格 = log EPS + log PE 的贡献与残差 |
| `t2_t3_consistency` | T2 反解的 g* 与 T3 隐含增长相差超过 1pp 时报警 |

---

## 7. 方法层修订

| 项 | 现状 | 目标 |
|---|---|---|
| T2 缺 g | 留空，Partial | 反解 g*（盈亏平衡实际增长），并给 g 的上界；报告"当前盈利收益率只有在实际 EPS 永续增长 ≥ g* 时才够" |
| T2 与 T3 口径 | T2 用实际、T3 用名义，只靠"同一 ERP 家族"联系 | 口径对照表（实际 / 名义、EPS / NOPAT、税率、汇率），并做交叉校验（`t2_t3_consistency`） |
| T3 | 单点、基数不明、无区间 | 六行固定块：增长价值占比、EV 桥、终值假设、再投资率、绝对量、基准率对照；基数必须是归一化 NOPAT；无 WACC 组件 ⇒ `not solvable` |
| 带 | 无诊断 | 有效样本量、单段钉住标记、带宽分位、EPS/PE 分解、归一化第二带；图注写实际窗口观测数 |
| cheap / expensive 门槛 | 只有 cheap 被扣 | 对称：峰值或未验证盈利上不得说 cheap；谷底或未验证盈利上不得说 expensive |
| 峰值盈利三说法 | `earnings-normalization.md`、`valuation-framework.md`、SKILL.md 三种处理 | 统一到分母评级 Clean / Watch / Unverified：Unverified（bridge 建不起来，或峰值且无中周期估计）⇒ T1–T3 不得使用 TTM，估值层 `evidence = gap`；T3 若仍要给出，必须在归一化基数上求解并展示 bridge，否则 T3 = Missing；Watch ⇒ 封顶 reasonable，且必须给 bridge 摘要与归一化倍数 |
| 盈利质量门槛词 | `questionable` / `poor` 不在 screens 的枚举里 | 对齐为 Clean / Watch / Suspected quality problem / Quality failure |
| 评分卡 | 六维锚点是形容词 | 数值锚点（见 16.D7 的建议表）；护城河保留为判断 + 证据列 |
| 基准率 | 无表，靠模型记忆 | 凡出现"与历史相比"必须给基准率表：Claim / Reference class / Window / Observed rate / Sample / Regime note / Source；缺表则 `conviction ≤ medium` |
| 共识记录 | 无 feed 时无处理 | 无 feed ⇒ 不得做 beat/miss 比较，远期倍数不得承载结论（与 6.2 一致） |
| 共享算例 | `implied-expectations.md` 两处错误 | 8% ROIC 下的 30x 是"模型无法支持"（最高可辩护 P/E = 1/r = 11.1x），不是"隐含 8.1% 增长"；P/B 捷径补上 g |
| 链式约束 | 20 行 + 裁决散文 | 3.5 的 21 行边界表 |
| 缺失层语义 | "neutral" 与 "`Unavailable`、封顶"并存 | 统一为后者（3.4） |

---

## 8. 链路与模式

### 8.1 mode → 必需层 / 文件矩阵（写入 skill-routing.md，由检查器校验）

| 模式 | 必需层 | 可选层 | 必需层为 gap 时 |
|---|---|---|---|
| quick | 该技能自有的层 | — | 该层 evidence = gap |
| full | regime、sector、company + valuation、catalyst、portfolio | trade_plan | evidence = gap；建设性立场 conviction = low |
| event | regime（context 级）、company + valuation、catalyst | sector、portfolio、trade_plan | 同上 |
| portfolio | portfolio、regime、company | sector、catalyst | 同上 |

### 8.2 修复 event 模式死路

现状：`event` 模式不含 regime 与 sector。当作缺失 ⇒ 封顶 `monitor closely` ⇒ `tradable setup` 不可达；
当作可跳过 ⇒ 链式约束里最有力的两条封顶规则失效。

方案：event 模式要求 **regime context 级**读数——每个轴一个有日期的指标，输出
`supportive / neutral / fragile` 三档，附两个指标名。它不是完整的 regime score，
但足以让 CC-01 / CC-02 生效。为此在 `market-regime-monitor` 新增轻量模式 `regime-context`
（最小输入：每轴 ≥ 1 个有日期的指标；输出深度：三档读数 + 两个指标 + 数据日期）。

### 8.3 trade-plan 的上游约束进入 gate

`tradable setup` ⇒ 上游 stance = `add-candidate`（C5 检查）。这条现在只写在散文里，
不在五个 domain gate 中，也不在 11 条 override 中。

### 8.4 各技能 mode 表增加 "Skips" 列

五个非个股技能的 mode 表只有"最小输入"与"输出深度"，没有说明跳过什么；desk 模式有 skip rule。
每张 mode 表增加一列，与 8.1 的矩阵一致。

---

## 9. 示例：同一标的走完整链路的一套

### 9.1 交付物

| 文件 | 内容 |
|---|---|
| examples/lens-v017-chain-nvda.html · .pdf · .png | 链路文档（Folio long-doc 或 equity-report 模板） |
| examples/data/chain-nvda-state.json | 状态卡；文档里所有数字的唯一来源 |
| examples/data/chain-nvda-band.csv | builder 调用 lens_calc 生成的带 + 诊断 |
| examples/data/chain-nvda-calibration.jsonl | 两行（open + reviewed），展示 schema 2 |
| examples/data/snapshots/ | 所用公开来源的 envelope（仅当许可允许提交时） |
| tools/examples/build_chain_case.py | 读状态卡 → HTML；不手敲数字 |
| tools/examples/folio_helpers.py | 从 build_examples_v09.py 抽出的 one_pager / table 等辅助函数 |

### 9.2 文档结构

1. 问题、模式、as_of、horizon；状态卡摘要
2. Regime：两轴表、读数、边界
3. Sector：周期阶段、关键驱动力、peer set、边界
4. Company & Valuation：Score Summary、四检验表、WACC 组件表、bridge、screens、资本配置、带图 + 诊断、EPS/PE 分解
5. Catalyst：评分卡、情景树、基准率表
6. Portfolio：集中度仪表、相关性簇、边界
7. Trade plan：Setup Quality、触发器、风险单位框架、时间止损
8. Label：多维标签、binding constraint、边界表、红队记录
9–14. Red Flags / Decision Impact / What Would Change The View / Data Freshness / Evidence Sources / Disclaimer

### 9.3 数字来源规则

- builder 只从状态卡与 lens_calc 的输出取数。
- 检查器规则 `example-numbers-traceable`：抽取 HTML 表格中的数字，逐个在状态卡 / band CSV 中查找；
  白名单为日期、页码、章节号、版本号。
- 检查器规则 `example-version-label`：版本标签等于 `VERSION`。
- 示例必须通过 `validate_output.py`（状态卡 + HTML），进 CI。

### 9.4 数据来源（决定 D3）

| 方案 | 做法 | 代价 |
|---|---|---|
| (a) 真实且可再分发 | 价格序列来自许可允许提交的来源，快照入库 | 需要找到这样的价格源 |
| (b) illustrative 价格 + 真实 EPS 与利率 | 价格路径标 `illustrative` 并带横幅；EPS、利率、宏观用真实快照 | 带在合成价格上计算，图注必须写明 |
| (c) 真实但不提交快照 | 构建时抓取，只提交导出件 | 不可离线复现，不推荐 |

### 9.5 旧示例处理

- 删除 `examples/lens-v09-*`（6 个案例 × 3 个文件）、`examples/lens-v013-valuation-read-nvda.*`、
  `examples/data/nvda-pe-ttm-illustrative.csv`、`examples/data/nvda-pe-band-folio.json`、`examples/assets/folio/` 下的旧产物。
- 删除 `tools/examples/build_examples_v09.py`、`build_valuation_band_case.py`、`build_folio_band.py`
  （先抽出辅助函数）。
- 更新 README.md / README.zh-CN.md 的覆盖表（六行指向同一案例）、`tools/examples/README.md`、
  AGENTS.md 中"六个 v0.9 案例 + v0.13 估值案例"的表述、`docs/valuation-band.md` 与 `.zh-CN.md` 对旧案例的引用、
  `docs/verification.md` 的 How To Run 里的示例文件名。

### 9.6 验收清单

见附录 B（40 项，来自对七个旧案例的审计）。

---

## 10. 上下文与文档

### 10.1 always-on 预算

| 文件 | 现状 | 目标 | 移出内容 |
|---|---|---|---|
| `skill-contract.md` | 5.8 KB | ≤ 8 KB | —（加入状态卡与输出档位） |
| `scoring-standard.md` | 19.1 KB | ≤ 12 KB | Score Direction 与 Red Flag Overrides 的细则、Falsifiable Triggers 的展开 |
| `data-discipline.md` | 16.6 KB | ≤ 12 KB | Consensus Estimates → consensus-record.md；Data Payloads From Scripts → market-data-feeds.md |
| `skill-routing.md` | 9.2 KB | ≤ 12 KB | —（加入 mode 矩阵） |
| `review-and-calibration.md` | 18.9 KB | ≤ 8 KB | Review Cadence、Review Record、Research Log、Calibration Log、Quarterly Report、Thesis Decay、Error Attribution、Calibration Rules → calibration.md |
| 合计 | 69.6 KB | ≤ 52 KB | |

### 10.2 拆分

- `review-and-calibration.md` → 核心（角色分离、发布前审查、红队）+ calibration.md。
- `data-discipline.md` → 核心 + consensus-record.md；payload envelope 移到 `market-data-feeds.md`。
- `equity-research/references/valuation-framework.md`（30.3 KB）→ valuation-read.md（四检验，约 14 KB）
  + valuation-band.md（带的构造与图契约，约 14 KB）；两者都从 `equity-research/SKILL.md` 路由。

### 10.3 mode → files 矩阵

8.1 的文件版，写在 `skill-routing.md`，由检查器校验：每个模式列出的文件存在；每个按需文件至少被一个模式或一个触发条件引用；核心文件不超过预算。

### 10.4 预期效果（如实）

- quick：SKILL.md 12–16 KB + 核心 52 KB ≈ 68 KB ≈ 17k tokens（现状约 86 KB ≈ 21k）。
- valuation-read：核心 + 方法文件（valuation-read 14、valuation-band 14、normalization 9、cost-of-capital 7、
  implied-expectations 8、EQ screens 11、capital-allocation 17、base-rates 5、feeds 9、data-sources 10、modes 7、
  red-flags 6、regional 5、sector-adjustments 4）≈ 190 KB ≈ 47k tokens（现状约 215 KB ≈ 54k）。
- 结论：瘦身对最重的模式只省约 13%。真正的收益是"模式 → 文件"可校验、核心文件有预算、
  触发条件不再宽到几乎全部命中。

### 10.5 文档更新

- AGENTS.md：仓库身份（加入工具层）、命令（test.sh、validate_output、lens_*）、不变量（新规则）、约定（状态卡、标签、日志）。
- README.md / README.zh-CN.md：覆盖表、脚本清单、日志说明、版本说明；双语 parity 由检查器保证。
- `docs/verification.md`：每个版本追加 round；V-01…V-22 的期望值改为新标签；新增 V-23…V-30。
- `docs/valuation-band.md` / `.zh-CN.md`：时点拼接、诊断、扩展后的 CLI。

---

## 11. 校验器与检查器变更

### 11.1 scripts/validate_skills.py

- `check_shared_reference_use` 改为递归（加固；本方案保持扁平布局）。
- 新增 `check_state_card_schema`：`references/state-card.schema.json` 是合法 JSON 且具备 required / enum / type。
- 新增 `check_feed_registry_parity`：scripts/feeds.json 的 feed_id 集合与 `market-data-feeds.md` 的表格一致。
- `check_examples` 不变（六行指向同一案例即可通过）。

### 11.2 scripts/check_consistency.py 新增规则

每条对应本次审计的一类缺陷；规则变更在 `docs/verification.md` 记一个 round。

| 规则 | 检查 |
|---|---|
| label-grammar | 反引号中形如标签的 token 必须是词汇表内的规范形式 |
| invented-label | 反引号中匹配 `(?:[a-z]+-)+(watch\|review\|candidate\|gap\|setup)`、不含 `/`、不以文件扩展名结尾、且不在 references/label-vocabulary.json（标签、domain read、保留词三类）中的 token 视为漂移 |
| vocabulary-crosswalk | 每个技能产生的 domain read 在 `scoring-standard.md` 有行；表中的每个 domain read 至少被一个技能产生 |
| trigger-count | 规则文件中不得出现 "3-5 triggers" / "3 to 5"；共享计数只有 2–4 |
| md-path-resolution | 反引号的 `*.md` 路径必须可解析 |
| mode-matrix | mode 矩阵里的层与文件存在；每个按需文件至少被一个模式或触发条件引用 |
| core-size-budget | 五个 always-on 文件不超过 10.1 的预算 |
| label-migration-only | 旧标签只允许出现在 CHANGELOG.md、`docs/verification.md`、references/label-migration.md |
| example-version-label | 示例的版本标签等于 `VERSION` |
| example-numbers-traceable | 示例 HTML 表格中的数字可在状态卡 / band CSV 中找到 |
| bilingual-parity | 两份 README 的覆盖行、案例、脚本清单一致 |
| provenance-enum | 反引号的 provenance 值在 4.3 的枚举内 |

### 11.3 CI

`.github/workflows/validate.yml` 在现有四步之后新增：

```bash
bash scripts/test.sh
python3 scripts/validate_output.py examples/data/chain-nvda-state.json examples/lens-v017-chain-nvda.html
python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json
```

CI 不联网。分两步上线：M1-14 加入 `bash scripts/test.sh`；M3-04 加入示例的两步。

### 11.4 规则上线顺序与旧示例豁免

规则必须在它依赖的内容落地之后上线，否则中间提交会红。

| 规则 | 上线 | 依赖 |
|---|---|---|
| label-grammar、invented-label、vocabulary-crosswalk、label-migration-only | M1-10 | M1-02、M1-03 |
| md-path-resolution、trigger-count | M1-10 | M1-04 |
| provenance-enum | M1-10 | M1-06 |
| mode-matrix | M1-10 | M1-12 |
| check_state_card_schema | M1-10 | M1-06 |
| core-size-budget | M1-11 | 瘦身完成 |
| bilingual-parity | M1-14 | 两份 README 同步更新 |
| check_feed_registry_parity | M2-01 | registry |
| example-version-label、example-numbers-traceable | M3-04 | 新示例 |

**旧示例豁免。** 验证器要求每个技能都映射到一个存在的案例，所以 v0.15 与 v0.16 必须继续携带旧示例
（与今天 v0.14 的情况相同），直到 M3-03 删除它们。`label-migration-only` 在 M1-10 上线时带一个
允许清单：`examples/lens-v09-*`、`examples/lens-v013-*`、`tools/examples/build_examples_v09.py`、
`tools/examples/build_valuation_band_case.py`、`tools/examples/build_folio_band.py`；M3-03 删除这些文件时
同时删除清单。两条示例规则到 M3-04 才上线，所以旧示例不会因版本标签被拦。这两个版本的 README 与
AGENTS.md 注明"示例为 v0.15 之前，正在替换"。

**本规划文件的去向。** 本文件与两份附录在实施期间保留在 `docs/`，并加入标签类规则的允许清单
（它们引用旧标签与新词汇）。实施完成后由你决定保留为历史记录或删除。

---

## 12. 任务表

### M1 — v0.15：规则自洽 + 多维标签 + 输出契约 + 日志（22.5 人日）

**M1-01 审计入档与分支**（P0 · 0.5d）
- 文件：`docs/verification.md`（追加 round）；新分支。
- 改动：把 15 条跨文件矛盾、95 条审计缺陷索引、旗舰案例逐条核对作为 review findings 追加到新 round（append-only，带 file:line）；从 `feat/pe-band-trend` 切出 `feat/v015-labels-contract`（D6）。
- 验收：round 以 `Not verified` 结尾；历史 round 未被修改；`main` 未动。

**M1-02 标签标准 v2**（P1 · 2.0d · 依赖 M1-01）
- 文件：`references/scoring-standard.md`（重写）、references/label-migration.md（新增）、references/label-vocabulary.json（新增；M1-03 补保留词）。
- 改动：第 3 节全部内容（维度、语法 G1–G7、边界、CC-01…CC-21、domain read 效果表、裁决、红队触发、衰减、校准 outcome、映射、术语替换）。
- 验收：`check-consistency.sh` 0 drift；`ladder-completeness` 规则改为新词汇检查；V-01、V-02、V-13 的期望值可由新规则推出。

**M1-03 全仓标签迁移**（P1 · 2.0d · 依赖 M1-02）
- 文件：6 个 SKILL.md、26 个技能 reference、13 个共享 reference、README ×2、`docs/valuation-band.md` ×2、AGENTS.md、`docs/verification.md`（V 场景期望值）。
- 改动：所有"映射到标签"的地方改为"产生边界"；删除 `hedge-review` 等非标签词；trade-plan 的 domain read 缩减为三个；portfolio 不再给名称分配标签；post-event 增加 inconclusive。
- 验收：`invented-label`、`label-migration-only`、`vocabulary-crosswalk` 三条规则通过。

**M1-04 规则一致性：15 条矛盾 + 附录 A 处置**（P1 · 3.0d · 依赖 M1-03）
- 文件：五个非个股技能的 SKILL.md 与 references、`equity-research/references/*`、`references/*`。
- 改动：附录 A 的 95 条逐条处置；每条要么修复，要么写明不做的理由。
- 验收：附录 A 每行的"处置"列非空；`check-consistency.sh` 0 drift；`validate-skills.sh` 通过。

**M1-05 算例、门槛词与对称门槛**（P5 · 0.5d）
- 文件：`references/implied-expectations.md`、`references/earnings-quality-screens.md`、`equity-research/references/valuation-framework.md`、`equity-research/SKILL.md`。
- 改动：修正两处算例；`questionable` / `poor` 对齐枚举；统一峰值盈利三说法；对称 cheap / expensive 门槛。
- 验收：`docs/verification.md` 的 Arithmetic Check 增加三项（价值驱动恒等式在 ROIC < r 时的可行性、P/B 捷径、对称门槛）。

**M1-06 状态卡 schema 与 provenance 轴**（P2 · 1.0d · 依赖 M1-02）
- 文件：references/state-card.schema.json（新增）、`references/skill-contract.md`、`references/data-discipline.md`、各 SKILL.md 的 workflow。
- 改动：4.1 的 schema；4.3 的 provenance 轴；每个技能的 workflow 增加"写状态卡"与"红队触发"两步；catalyst 增加 `event_date` 字段。
- 验收：schema 通过 `check_state_card_schema`；手工构造的三个状态卡（full / event / gap）能通过校验。

**M1-07 输出档位**（P2 · 0.5d · 依赖 M1-06）
- 文件：`references/skill-contract.md`、各 SKILL.md 的 Output Template。
- 改动：4.2 的 full / condensed 与 condensed 必含项。
- 验收：validator 的 STR-4 检查可运行。

**M1-08 validate_output**（P2 · 2.5d · 依赖 M1-06、M1-07）
- 文件：scripts/validate_output.py（新增）、scripts/test_validate_output.py（新增）、scripts/test.sh（新增）。
- 改动：4.4 的约 35 项检查；标准库；Markdown 与 HTML 两种输入。
- 验收：每项检查各有一个通过用例与一个失败用例；`bash scripts/test.sh` 通过。

**M1-09 lens_log 与日志默认开启**（P6 · 2.5d · 依赖 M1-06）
- 文件：scripts/lens_log.py（新增）、scripts/test_lens_log.py（新增）、references/calibration.md（新增）、
  `references/review-and-calibration.md`、`references/skill-contract.md`、README ×2。
- 改动：第 5 节的全部设计；calibration schema 2；`disabled` 开关；隐私边界。
- 验收：init / write / validate / append / close / due / report 七个子命令各有测试；schema 1 的旧行可读。

**M1-10 检查器与验证器规则**（P1、P7 · 1.5d · 依赖 M1-03）
- 文件：`scripts/check_consistency.py`、`scripts/validate_skills.py`、scripts/test_check_consistency.py（新增）。
- 改动：11.1 与 11.2 中标注为 M1-10 的规则（见 11.4）；旧示例豁免清单。
- 验收：每条新规则有一个会触发它的 fixture；`0 drift across 16 rules`。

**M1-11 上下文瘦身 I**（P7 · 1.5d · 依赖 M1-04）
- 文件：五个 always-on 文件、references/calibration.md、references/consensus-record.md、`references/market-data-feeds.md`、各 SKILL.md 的路由。
- 改动：10.1 与 10.2 的移出与拆分。
- 验收：`core-size-budget` 通过；每个新文件都被路由；dist 重建后 `REQUIRE_DIST=1` 通过。

**M1-12 模式矩阵与 event 模式**（P1 · 1.5d · 依赖 M1-04）
- 文件：`references/skill-routing.md`、`market-regime-monitor/SKILL.md`、五个非个股技能的 mode 表。
- 改动：8.1–8.4。
- 验收：`mode-matrix` 规则通过；V-02（full 模式缺层）在新规则下可判定。

**M1-13 V-01…V-22 重跑**（P6 · 2.5d · 依赖 M1-08、M1-09、M1-12）
- 改动：在干净会话里逐条跑 22 个场景，记录结果；失败的修规则或修场景期望。
- 验收：`docs/verification.md` 的矩阵不再有 `Not run`；每条失败都有记录。

**M1-14 发布 v0.15**（1.0d · 依赖 M1-13）
- 文件：`VERSION`、CHANGELOG.md、6 个 SKILL.md 的 metadata.version、README ×2、AGENTS.md、`docs/verification.md`、`.github/workflows/validate.yml`。
- 改动：版本号同步；bilingual-parity 规则上线；CI 加入 `bash scripts/test.sh`。
- 验收：validate / check-consistency / build / REQUIRE_DIST / test.sh 全绿。

### M2 — v0.16：数据层 + 方法层（17.5 人日）

**M2-01 单一 feed registry**（P4 · 2.0d）
- 文件：`references/market-data-feeds.md`（重写）、scripts/feeds.json（新增）、`equity-research/references/data-sources.md`、`scripts/validate_skills.py`（parity 检查）。
- 改动：6.1 的列与候选 feed；新增 Documented public API 分类；playbook 与 registry 互链。
- 验收：`check_feed_registry_parity` 通过；每个方法需要的输入在 registry 或 6.2 矩阵里有行。

**M2-02 可用性矩阵与 T2-Substitute**（P4、P5 · 1.0d · 依赖 M2-01）
- 文件：`references/market-data-feeds.md`、`equity-research/references/valuation-framework.md`。
- 改动：6.2；T2-Substitute 的定义与"不能单独抬高 stance"的规则。
- 验收：港股 / A 股的 T2 状态在运行前可判定；V-27 场景可跑。

**M2-03 lens_data**（P4 · 3.0d · 依赖 M2-01）
- 文件：scripts/lens_data.py（新增）、scripts/test_lens_data.py（新增）、`.gitignore`。
- 改动：6.3 的四个子命令与全部约束。
- 验收：离线测试覆盖 envelope、限流、重试、退出码、禁用 feed、缺少 `LENS_CONTACT`；不联网。

**M2-04 时点拼接与 pe_band_chart 扩展**（P4 · 2.0d · 依赖 M2-03）
- 文件：scripts/lens_data.py（pit）、`scripts/pe_band_chart.py`、scripts/test_pit.py（新增）、`docs/valuation-band.md`、`docs/valuation-band.zh-CN.md`。
- 改动：6.4 与 6.5。
- 验收：重述测试通过；向后兼容 `date,pe` 输入；诊断 JSON 含有效样本量与钉住区间。

**M2-05 lens_calc**（P5 · 2.5d）
- 文件：scripts/lens_calc.py（新增）、scripts/test_lens_calc.py（新增）。
- 改动：6.6 的全部函数。
- 验收：每个函数有已知答案的测试，包括 8% ROIC / 30x 判为 `not solvable`、最高可辩护 P/E = 1/r。

**M2-06 方法文件修订**（P5 · 3.0d · 依赖 M2-05）
- 文件：`references/implied-expectations.md`、`references/cost-of-capital.md`、`references/base-rates.md`、
  `references/earnings-quality-screens.md`、`references/capital-allocation-record.md`、
  `equity-research/references/valuation-framework.md`、`earnings-normalization.md`、`modes.md`、`sector-adjustments.md`。
- 改动：第 7 节的全部条目。
- 验收：每条方法都能在 lens_calc 找到对应函数；基准率表要求写入模板。

**M2-07 各技能数据源对齐**（P4 · 1.5d · 依赖 M2-01）
- 文件：五个非个股技能的 data-sources.md / indicator-definitions.md / data-inputs.md / risk-and-execution.md。
- 改动：附录 A 中标记为 M2-07 的条目；每个指标要么有 feed_id，要么默认 `Unavailable`。
- 验收：没有任何指标"无来源且无默认状态"。

**M2-08 新增 V 场景并跑**（P6 · 1.5d · 依赖 M2-04、M2-06）
- 文件：`docs/verification.md`。
- 改动：V-23 状态卡往返；V-24 标签语法；V-25 日志默认开启与关闭；V-26 快照可复现；V-27 T2-Substitute；
  V-28 带钉住诊断；V-29 基准率表必需；V-30 校准 outcome 按维度。
- 验收：8 条全部有结果。

**M2-09 发布 v0.16**（1.0d）
- 文件：同 M1-14（不含 CI 步骤）。
- 验收：同 M1-14。

### M3 — v0.17：链路示例 + 校准闭环（11.0 人日）

**M3-01 示例数据与状态卡**（P3 · 2.0d · 依赖 M2-04、M2-06）
- 文件：examples/data/chain-nvda-state.json、chain-nvda-band.csv、chain-nvda-calibration.jsonl、snapshots/。
- 改动：按 D3 的方案准备数据；状态卡覆盖六层。
- 验收：状态卡通过 schema 与 `validate_output`；每个决定性数字有来源与 provenance。

**M3-02 builder 与渲染**（P3 · 2.5d · 依赖 M3-01）
- 文件：tools/examples/build_chain_case.py（新增）、tools/examples/folio_helpers.py（新增）。
- 改动：9.2 的文档结构；Folio 嵌入与 verify-drawing-host；PDF / PNG 渲染。
- 验收：HTML 中没有 builder 内的财务数字字面量；`example-numbers-traceable` 通过。

**M3-03 删除旧案例与文档更新**（P3 · 1.0d · 依赖 M3-02）
- 文件：见 9.5；另含 `docs/verification.md` 的 How To Run 里的示例文件名、`scripts/check_consistency.py` 的旧示例豁免清单。
- 验收：`validate-skills.sh` 的示例覆盖通过（六行指向同一案例）；README 双语 parity 通过。

**M3-04 示例合规进 CI**（P2、P3 · 1.0d · 依赖 M3-02）
- 文件：`.github/workflows/validate.yml`、`scripts/check_consistency.py`。
- 改动：CI 加入示例的两步；两条示例规则上线。
- 验收：CI 五步全绿。

**M3-05 校准闭环演示**（P6 · 1.0d · 依赖 M1-09、M3-01）
- 文件：examples/data/chain-nvda-calibration.jsonl、references/calibration.md。
- 改动：从示例状态卡派生两行校准记录；生成一份季度报告样例（docs/）。
- 验收：`lens_log.py report` 能从示例数据生成报告。

**M3-06 上下文瘦身 II 与双语 parity**（P7 · 1.5d）
- 文件：`equity-research/references/valuation-framework.md` → valuation-read.md + valuation-band.md；
  `equity-research/SKILL.md`；README ×2。
- 验收：`mode-matrix` 与 `bilingual-parity` 通过；valuation-read 的加载量 ≤ 50k tokens。

**M3-07 全量 V 复跑与发布 v0.17**（P6 · 2.0d）
- 文件：同 M1-14。
- 验收：30 个场景全部有结果；`docs/verification.md` 追加 round。

---

## 13. 发布节奏与提交切分

| 版本 | 内容 | 任务 | 状态要求 |
|---|---|---|---|
| v0.15 | 规则自洽、多维标签、状态卡、输出契约、校验器、日志、上下文 I、模式矩阵 | M1-01…M1-14 | 每个 commit 后 validate / check-consistency / build / REQUIRE_DIST 全绿 |
| v0.16 | 数据层、方法层 | M2-01…M2-09 | 同上，加 test.sh |
| v0.17 | 链路示例、校准闭环、上下文 II | M3-01…M3-07 | 同上，加示例的 validate_output |

v0.15 内部切成 6 个可独立 review 的提交：

1. 审计入档（`docs/verification.md` round）
2. 标签标准 v2 与全仓迁移（M1-02、M1-03）
3. 规则一致性（M1-04、M1-05）
4. 状态卡、输出档位、provenance、模式矩阵（M1-06、M1-07、M1-12）
5. 工具与检查器（M1-08、M1-09、M1-10）
6. 上下文瘦身 I、V 场景重跑、发布（M1-11、M1-13、M1-14）

---

## 14. 工作量、关键路径、可裁剪清单

| 里程碑 | 人日 |
|---|---|
| M1 | 22.5 |
| M2 | 17.5 |
| M3 | 11.0 |
| 合计 | 51.0 |

说明：这是 AI 辅助下的工作量单位；连续推进约 4–6 周日历时间。之前口头估的"20–25 天"是核心路径
（不含 95 条审计处置、lens_calc、V 场景重跑）；详细清单把它们算进来之后是 51。

**关键路径**：M1-02 → M1-03 → M1-06 → M1-08 → M1-13 → M1-14；M2-01 → M2-03 → M2-04 → M3-01 → M3-02 → M3-07。

**可并行**：工具层任务（M1-08、M1-09、M2-03、M2-04、M2-05）与规则文本任务互不依赖。

**裁剪清单**（按顺序砍）：

| 砍掉 | 省 |
|---|---|
| lens_calc 的 frames 基准率（可选功能） | 0.5 |
| T2-Substitute（矩阵里先标 Missing） | 1.0 |
| HKEX / CNINFO 自动抓取（保持 manual） | 1.0 |
| 新增 V 场景先做 4 条而不是 8 条 | 1.0 |
| 上下文瘦身 II（valuation-framework 拆分） | 1.5 |
| 双语 docs 只改受影响段落 | 0.5 |
| regime 的期限溢价指标 | 0.5 |
| lens_calc 只保留 WACC、所需利差、反向 DCF、带诊断 | 1.0 |

全部砍掉约 45 人日。

---

## 15. 风险与缓解

| ID | 风险 | 缓解 |
|---|---|---|
| R1 | 标签迁移漏改（约 400 处、30 个文件） | invented-label 与 label-migration-only 规则；M1-03 后跑 V 场景 |
| R2 | 一次性大改难以 review | 6 个提交切分，每个校验绿；3 个版本 |
| R3 | 抓取工具的 ToS、隐私与供应链风险 | 标准库；vendor 默认禁用；联系信息与密钥只来自环境变量；快照 gitignore；下载内容不执行；测试离线 |
| R4 | 示例价格数据许可 | D3 |
| R5 | V 场景需要干净会话与人工判断 | 每版本预留 2–2.5 天；不可脚本化 |
| R6 | 指标阈值与评分卡锚点是判断 | 标为 lens 默认值；给出来源或标 `estimated`；纳入季度校准的规则变更提案 |
| R7 | 日志默认开启产生用户未预期的本地文件 | 首次说明一句；`research-log/disabled`；README 写明删除方法 |
| R8 | 检查器规则膨胀 | 每条规则对应一条真实缺陷；规则变更写入 verification round |
| R9 | 上下文预算仍超（valuation-read 约 47k） | 接受并记录；必要时把 capital-allocation 的 A 股部分拆出 |
| R10 | 估计偏乐观 | 预留 20% 缓冲 |

---

## 16. 需要你拍板的决定

| ID | 决定 | 选项 | 推荐 |
|---|---|---|---|
| D1 | stance 词汇 | (a) add-candidate / hold / trim-review / exit-review / avoid；(b) 保留 `hold/watch` 字面以减小迁移 | (a) |
| D2 | 日志隐私边界 | (a) 只存标的、日期、标签、触发器、聚合暴露，不存权重明细与成本；(b) 允许存权重 | (a) |
| D3 | 示例价格数据 | (a) 真实快照且许可允许提交；(b) illustrative 价格 + 真实 EPS 与利率，带横幅；(c) 真实但不提交快照 | (b) 过渡；找到可再分发来源则 (a) |
| D4 | 发布节奏 | (a) 3 个版本；(b) 5 个版本（M1 拆成"标签与规则"和"契约与工具"） | (a) |
| D5 | vendor 端点 | (a) 保留在 registry、默认禁用、仅本地快照；(b) 完全移出 | (a) |
| D6 | 分支基点 | (a) 从 `feat/pe-band-trend` 切新分支；(b) 先把 `feat/pe-band-trend` 合入 main 再切 | (a) |
| D7 | 评分卡锚点 | (a) 数值锚点（下表）；(b) 降级为"判断 + 证据列"，不再打印总分 | (a)，锚点标为默认值 |
| D8 | 旧标签兼容 | (a) v0.15 起只接受新标签，旧内容靠映射表读；(b) 允许一个版本的过渡期 | (a) |

D7 建议锚点（待你 review；这些是判断，不是来源）：

| 维度 | 3 | 2 | 1 | 0 |
|---|---|---|---|---|
| ROIC 持久性 | 近 3 年每年 ROIC ≥ WACC + 5pp | 近 5 年中 ≥ 4 年 ROIC ≥ WACC | 近 5 年中 2–3 年 ROIC ≥ WACC | 近 5 年中 ≥ 4 年 ROIC < WACC |
| 资产负债表安全 | 净现金，或净债务/EBITDA ≤ 1.0 且 24 个月内无到期 | ≤ 2.0 | ≤ 3.5 | > 3.5，或 12 个月内有到期 / 契约测试 |
| FCF 质量 | 近 3 年每年 FCF/NI ≥ 0.9 | 平均 ≥ 0.7 | 0.4–0.7 或波动大 | < 0.4 或为负 |
| 盈利质量 | 0–1 项 breach | 2–3 项 | 4–6 项 | ≥ 7 项 |
| 资本配置 | disciplined | adequate | value-leaking | destructive |
| 护城河 | 不设数值锚点：写明机制 + 3 年定价权或份额稳定的证据；分数是判断，证据列必填 | | | |

### 不做的事

新技能；新的共享方法文件（除 calibration.md、consensus-record.md、label-migration.md）；任何第三方依赖或运行时；
合入 main；推送；`references/` 之外的目录结构变更。

---

## 17. 与仓库现有不变量的对照

| 现有不变量 | 本方案下的变化 |
|---|---|
| Frontmatter（name / description / license / metadata.version） | 不变 |
| Reference routing | 不变；新增的 .md 必须被路由；state-card.schema.json 不是 .md，由 `skill-contract.md` 提及 |
| Output blocks（六个必填块与免责声明） | 不变 |
| Agent metadata | 不变 |
| Version consistency | 每个版本同步 `VERSION`、6 个 SKILL.md、CHANGELOG |
| Example coverage | 六行指向同一案例；旧案例删除 |
| Dist packages | 工具层不进 dist；`references/` 下的新文件会进 dist，必须重建 |
| Wording invariants | 旧标签规则改为"只允许在三个文件出现"；新增 12 条规则 |
| Docs parity | 增加 `bilingual-parity` 检查 |
| Verification round log | 只追加；V 场景期望值随标签体系更新，并在 round 里说明 |
| `.gitignore` | 增加 data/snapshots/ |

---

## 附录

- 附录 A：非个股技能审计的逐条处置（95 条）— [implementation-plan-appendix-a.md](implementation-plan-appendix-a.md)
- 附录 B：新示例的验收清单（40 项）— [implementation-plan-appendix-b.md](implementation-plan-appendix-b.md)

