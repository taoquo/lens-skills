# 附录 A：非个股技能审计的逐条处置（95 条）

配套文件：[implementation-plan.md](implementation-plan.md)（第 12 节是任务表）。

**来源。** 本次会话对五个非个股技能 31 个文件（5 个 `SKILL.md` + 26 个 `references/*.md`）的逐文件审计，
每条都带 file:line。其中 A-SEC-12、A-CAT-15、A-TRD-02 三处我已逐行复核原文；其余条目来自子代理审计，
实施时逐条打开原文确认（多数是一行改动）。

**处置类别。** 修 = 改规则；标 = 给出来源或默认状态；块 = 改为条件块；删 = 删除或合并；设 = 设计决定。

**任务。** 指向主文件第 12 节的 M1 / M2 / M3 任务。

---

## A-X 跨技能（3）

| ID | 位置 | 问题 | 处置 | 任务 |
|---|---|---|---|---|
| A-X-01 | 五个技能的 mode 表 | 只有"最小输入"与"输出深度"，没有说明跳过什么 | 修：增加 Skips 列，与 8.1 矩阵一致 | M1-12 |
| A-X-02 | 五个技能的 workflow | `review-and-calibration.md` 被路由但只有一个技能用到；都没有红队与状态卡步骤 | 修：每个 workflow 增加"写状态卡"与"红队触发"两步 | M1-06 |
| A-X-03 | `market-regime-monitor/SKILL.md:74,156,212,218`；`sector-industry-research/SKILL.md:164` | 触发器 3-5 与共享 2-4 冲突 | 修：统一 2-4；trigger-count 规则 | M1-04、M1-10 |

## A-REG market-regime-monitor（24）

| ID | 位置 | 问题 | 处置 | 任务 |
|---|---|---|---|---|
| A-REG-01 | `market-regime-monitor/references/indicator-definitions.md:58` | 裸文件名 `cost-of-capital.md` 解析不到 | 修：改为可解析路径，并由 regime 的 SKILL.md 路由；md-path-resolution 规则 | M1-04、M1-10 |
| A-REG-02 | `SKILL.md:125`；`references/data-sources.md:20`；`references/indicator-definitions.md:63-64` | 情绪轴的估值输入是 forward P/E，而自家定义把它判为 `Unverified` | 修：承载读数的估值输入改为 trailing、cap-weighted 的指数 PE(TTM)；forward P/E 移出 | M1-04 |
| A-REG-03 | `references/indicator-definitions.md:47,59` | 需要的指数 PE(TTM) 与 10 年分位没有任何来源（六个指数） | 标：可用性矩阵标 `Unavailable`；data-sources 列出候选 Tier 3 供应商并写明上限 | M2-02、M2-07 |
| A-REG-04 | `references/indicator-definitions.md:50` | "growth-adjusted ERP" 里的 payout-adjusted expected real growth 未定义 | 修：改为与 T2 一致的所需利差（市场层 β = 1 时为 ERP − g_real）；g 无来源时只有 level | M1-04、M2-06 |
| A-REG-05 | `references/indicator-definitions.md:18,20` | "local real-rate proxy" 与期限溢价无方法 | 设：有同币种 breakeven 才算真实利率，否则 `Unavailable`；期限溢价移出（或接 FRED 序列，待 health 核实） | M1-04、M2-01 |
| A-REG-06 | `references/data-sources.md` | 13 个流动性指标中 6 个、7 个情绪指标中 2 个没有来源 | 标：对齐 registry；无来源的默认 `Unavailable` | M2-07 |
| A-REG-07 | `SKILL.md:107-113`；`references/indicator-definitions.md:25-26` | 仪表缺信用指标，而自家 reference 说信用必须有 | 修：仪表加入 HY OAS 与 IG OAS 两行 | M1-04 |
| A-REG-08 | `SKILL.md:132` | 要求把每个指标分为 supportive / neutral / watch / alert，但只有 3 个指标有阈值 | 修：增加阈值表（见下方注） | M1-04 |
| A-REG-09 | `references/scoring-model.md:14,20-25` | 轴分无聚合规则；带宽是绝对值而指标数从 4 到 13 不等 | 修：轴分 = 有效指标得分之和 ÷ 有效指标数，归一到 [-2, +1]；少于最小数量时轴标 partial | M1-04 |
| A-REG-10 | `references/scoring-model.md:22`；`SKILL.md:142-148` | 情绪轴在矩阵里没有正向格 | 修：增加 "washed out (supportive)" 格，附恐惧 / 投降 / 强平的证据条件 | M1-04 |
| A-REG-11 | `SKILL.md:97`；`references/scoring-model.md:43` | Tier-3-only 的上限一处是 Medium、一处是 Low | 修：统一为 `conviction ≤ medium`（标签 v2 吸收 confidence 上限） | M1-02、M1-04 |
| A-REG-12 | `SKILL.md:136`；`references/scoring-model.md:43` | Low 的两个定义；其中一个与共享的 `Lagged` 规则冲突 | 修：统一到共享定义；`Lagged` 对结构性读数是 full weight | M1-04 |
| A-REG-13 | `references/scoring-model.md:31-35` | Data Weighting 没有 `Lagged` 行，而它是该技能最常见的等级 | 修：增加 `Lagged` 行 | M1-04 |
| A-REG-14 | `SKILL.md:29,69`；`references/data-sources.md:62-63`；`references/scoring-model.md:41` | 同一要求有三种最小数量 | 修：`regime-score` 每轴 ≥ 2；`regime-context` 每轴 ≥ 1 | M1-04、M1-12 |
| A-REG-15 | `SKILL.md:74,156,212,218` | 触发器 3-5 | 修：2-4 | M1-04、M1-10 |
| A-REG-16 | `SKILL.md:144-148` | 矩阵的 label-impact 列用了非标签词（hedge-review、staged risk-on watch 等） | 修：改写为维度边界；invented-label 规则 | M1-03、M1-10 |
| A-REG-17 | `SKILL.md:195-197` | 没有 0–3 评分卡却输出 Score Summary | 修：换成 `Regime Axes` 读数表（共享例外） | M1-04 |
| A-REG-18 | `SKILL.md:128` | "0 overheating warnings" 未定义 | 修：定义为情绪轴上状态为 alert 的指标数 | M1-04 |
| A-REG-19 | `SKILL.md:32,70` | "binding axis" 未定义 | 修：归一化得分较低的轴；平手取数据质量较差的轴 | M1-04 |
| A-REG-20 | `SKILL.md:193` | 记分行的 `x` 未定义 | 修：改为箭头 | M1-04 |
| A-REG-21 | `SKILL.md:31` | `prior-call-review` 模式没有输出槽 | 块：模板增加条件块 `Prior Call Review` | M1-04 |
| A-REG-22 | `SKILL.md:58`；`references/data-sources.md:19,21` | prime-broker 报告被归为 Tier 2，但来源清单里只有 Tier 3 | 修：改为 Tier 3 | M1-04 |
| A-REG-23 | `SKILL.md:49`；`references/regional-transmission.md` | 被路由但没有工作流步骤，也没有方法 | 修：`cross-market-transmission` 模式增加一步与一张传导表（渠道、方向、滞后窗口、有日期来源） | M1-04 |
| A-REG-24 | 全技能；`trade-plan-risk-manager/references/risk-and-execution.md:67` | regime 读数没有保质期，由 trade-plan 从外部断言 | 修：在 regime 技能定义（战术 5 个交易日、多月 20 个交易日）；trade-plan 改为引用 | M1-04 |

> **A-REG-08 的阈值表起点**（lens 默认值，标 `estimated`，待 review；不是来源）：
> HY OAS（bp）< 300 supportive / 300–450 neutral / 450–600 watch / > 600 alert；
> IG OAS（bp）< 80 / 80–110 / 110–150 / > 150；
> 10 年真实利率不设绝对阈值，用 1 年分位：< 30 supportive / 30–70 neutral / 70–90 watch / > 90 alert；
> VIX < 16 / 16–22 / 22–30 / > 30。其余指标在 M1-04 中补齐或默认 `Unavailable`。

## A-SEC sector-industry-research（16）

| ID | 位置 | 问题 | 处置 | 任务 |
|---|---|---|---|---|
| A-SEC-01 | `SKILL.md:69`；`references/industry-cycle-framework.md:9-13`；`references/research-to-trade.md:11` | 三套周期词汇，没有一个与共享表的七个 domain read 对应 | 修：建立"五阶段 + mixed by segment → 七个 domain read"对照表；domain read 只产生边界 | M1-03、M1-04 |
| A-SEC-02 | `SKILL.md:35`；`references/industry-cycle-framework.md:26-32` | 九种 archetype 中三种（capital-intensive、export-driven、policy-heavy）没有调整 | 修：补齐调整，或从清单移除 | M1-04 |
| A-SEC-03 | `SKILL.md:173`；`references/data-sources.md:42` | 两版 Data Check 表（10 列 vs 9 列） | 删：统一为 10 列版（含 Freshness 与 provenance） | M1-04 |
| A-SEC-04 | `references/peer-comparison.md:9,24` | 使用 T4 但没有定义、没有路由 | 修：SKILL.md 为 `peer-map` 模式路由 T4 所在文件 | M1-04、M3-06 |
| A-SEC-05 | `references/peer-comparison.md:24`；`equity-research/references/valuation-framework.md:358` | peer 协议与它声称服务的 T4 规则不一致 | 修：少于 5 个、混合口径或日历、后加名称、IQR 异常一律 `Missing` 并写原因 | M1-04 |
| A-SEC-06 | `references/peer-comparison.md:13,14,30` | "写五个"与"五个以上" | 修：统一为至少五个 | M1-04 |
| A-SEC-07 | `references/peer-comparison.md:62` | "top three names" 未定义 | 修：定义为 peer set 内市值前三 | M1-04 |
| A-SEC-08 | `references/peer-comparison.md:87` | "ROIIC on both bases" 未定义 | 修：改为"报告口径与归一化口径的 ROIIC"，并路由 `capital-allocation-record.md` | M1-04 |
| A-SEC-09 | `SKILL.md:116,161`；`references/research-to-trade.md:98` | 要求 catalyst window 与 portfolio overlap，但没有路由、没有来源 | 修：路由 catalyst 的 `sector-event-checklists.md` 与 portfolio 的 `exposure-framework.md`；无数据时 `Unavailable` | M1-04 |
| A-SEC-10 | `SKILL.md:131,140,157` | 三个条件块被无条件要求 | 块：标为条件块；未构建时省略并在状态卡记 `skipped` | M1-04 |
| A-SEC-11 | `SKILL.md:164,166` | 两个触发器块，计数冲突 | 删：全部触发器只在 What Would Change The View（2–4） | M1-04 |
| A-SEC-12 | `SKILL.md:33` 与 `SKILL.md:98-99` | 周期阶段门槛两处强度不同（已复核：一处允许单侧、一处禁止） | 修：需求与供给 / 价格两侧各需 ≥ 1 个有日期指标；只有一侧则不给阶段 | M1-04 |
| A-SEC-13 | `SKILL.md:111,128` | "Key Forces" 没有方法 | 修：机制 + 有日期证据 + 受影响利润池 + 方向；1–3 条 | M1-04 |
| A-SEC-14 | `SKILL.md:110`；`references/industry-cycle-framework.md:22` | 工作流漏掉资产负债表 | 修：补入 | M1-04 |
| A-SEC-15 | `SKILL.md:144-146` | Score Summary 的维度未定义 | 修：用六维 subsector 评分卡作为维度来源 | M1-04 |
| A-SEC-16 | `references/research-to-trade.md:32` | 分数方向说明对两个维度含糊 | 修：重写 | M1-04 |

## A-CAT catalyst-event-monitor（18）

| ID | 位置 | 问题 | 处置 | 任务 |
|---|---|---|---|---|
| A-CAT-01 | `references/market-pricing.md:13,21,26`；`SKILL.md:34,98` | 传闻事件在其他四项满分时仍可得 12 分成为 priority catalyst | 修：timing 或 financial impact 为 0（或 `Unavailable`）时，总分档位不得高于 monitor | M1-04 |
| A-CAT-02 | `references/market-pricing.md:9,15` | 缺失数据与"已定价"同为 0 分 | 修：0 = 不可得（该维度 `Unavailable`，不计入总分）；1 = 已定价 / 无缺口 | M1-04 |
| A-CAT-03 | `references/market-pricing.md:23-24`；`SKILL.md:179` | 分数档产出 "watchlist only"、"likely noise"，不在任何词汇表里 | 修：登记为 catalyst 的 domain read 并给边界 | M1-03、M1-04 |
| A-CAT-04 | `references/event-taxonomy.md:20-23`；`references/market-pricing.md` | hard / soft / narrative / noise 与分数从不结合 | 修：只有 hard 催化可成为 priority catalyst；narrative ⇒ `conviction ≤ low` | M1-04 |
| A-CAT-05 | `SKILL.md:108-118,179` | 没有"总分 → 读数 → 边界"这一步 | 修：增加第 12 步 | M1-04 |
| A-CAT-06 | `references/scenario-framework.md:60-64`；`SKILL.md:166` | 要求的基准率表在模板里没有位置 | 块：增加条件块 `Base Rates` | M1-04、M2-06 |
| A-CAT-07 | `SKILL.md:166`；`references/scenario-framework.md:41` | 两版情景树表 | 删：统一 | M1-04 |
| A-CAT-08 | `references/post-event-review.md:29-37`；`SKILL.md:175` | post-event 的交付物没有模板块 | 块：增加条件块 `Post-Event Review` | M1-04 |
| A-CAT-09 | `references/post-event-review.md:12`；`SKILL.md:169`；`references/scenario-framework.md:68-76` | 价格反应词汇不一致 | 修：统一为七种 | M1-04 |
| A-CAT-10 | `references/post-event-review.md:11,12` | 步骤编号重复（两个 5） | 修 | M1-04 |
| A-CAT-11 | `references/post-event-review.md:25`；`SKILL.md:118` | "inconclusive" 没有共享映射 | 修：加入 post-event domain read，效果 `evidence = partial` | M1-03 |
| A-CAT-12 | `references/post-event-review.md:13` | 复核后不写标签后果 | 修：增加一步，按 post-event 行应用边界 | M1-04 |
| A-CAT-13 | `references/data-sources.md:20-23`；`SKILL.md:76,158` | implied move、IV rank、short interest、borrow cost、consensus 没有来源 | 标：可用性矩阵写明；规则改为缺失时 market pricing 维度 `Unavailable` 而不是 0 | M1-04、M2-02、M2-07 |
| A-CAT-14 | `SKILL.md:152,165` 与 `SKILL.md:34,98` | 模板强制要求被 gate 禁止的块 | 块：改为条件块 | M1-04 |
| A-CAT-15 | `SKILL.md:92`；`references/data-discipline.md:262` | 未来 `as_of` 规则与共享的用户输入一致性检查冲突（已复核） | 修：引入 `event_date`（可为未来）与 `as_of`（分析日，不得为未来） | M1-04、M1-06 |
| A-CAT-16 | `references/scenario-framework.md:39,47` | "三个情景除非二元"自相矛盾 | 修：二元事件恰好两个情景，其余 2–3 个 | M1-04 |
| A-CAT-17 | `SKILL.md:136-138` | Score Summary 的维度未定义 | 修：用五维事件评分卡 | M1-04 |
| A-CAT-18 | `SKILL.md:110` | "total priority" 被列为评分维度 | 修：移出维度清单 | M1-04 |

## A-POR portfolio-risk-monitor（18）

| ID | 位置 | 问题 | 处置 | 任务 |
|---|---|---|---|---|
| A-POR-01 | `SKILL.md:113` 与 `SKILL.md:104`；`references/quant-risk-framework.md:52` | 量化快照有三条不同指令 | 修：有收益历史则构建；没有则只给定性簇表，量化块省略并在状态卡记 `gap` | M1-04 |
| A-POR-02 | `SKILL.md:73`；`references/scoring-standard.md:163` | risk-concentrated 读数与强制 trim / exit 规则不存在于任何步骤或块 | 修：增加步骤与块（前三大权重、单一名称上限、簇占比的阈值）与强制规则 | M1-04 |
| A-POR-03 | `references/scoring-standard.md:198`；`references/priority-framework.md:25`；`references/exposure-framework.md:26-40` | 簇约束没有实现 | 修：已有高集中簇的新名称 `stance ≠ add-candidate` | M1-04 |
| A-POR-04 | `references/priority-framework.md:7`；`SKILL.md:150` | 优先级评分没有聚合、没有档位 | 修：定义为优先级排序（high / medium / low），不是研究标签 | M1-04 |
| A-POR-05 | `SKILL.md:115`；`references/priority-framework.md:11-18` | 工作流的排序标准（7 项）与评分卡（6 维）不一致 | 修：对齐到六维 | M1-04 |
| A-POR-06 | `SKILL.md:116,154`；`references/priority-framework.md:22-30`；`references/rebalance-watch.md:19-25` | 同一分类有三套标签枚举 | 设：组合技能不再给名称分配研究标签；读取状态卡的上游标签（没有则 `Unavailable`）并只加边界 | M1-03、M1-04 |
| A-POR-07 | `references/exposure-framework.md:19`；`SKILL.md:51`；`references/data-inputs.md:27` | Direction 暴露检查没有输入字段 | 修：归一化表与快照增加 direction 列 | M1-04 |
| A-POR-08 | `SKILL.md:91`；`references/data-inputs.md:27,36` | portfolio 的 as_of 没有字段 | 修：增加 portfolio_date 列 | M1-04 |
| A-POR-09 | `SKILL.md:93`；`references/data-inputs.md:45-49` | FX 要求没有字段、没有来源 | 修：增加 fx_rate / fx_date 列；来源进 registry；没有则 `Unavailable` | M1-04、M2-07 |
| A-POR-10 | `references/quant-risk-framework.md:20`；`references/data-inputs.md:9-19` | 压力相关性没有输入 | 修：增加可选收益历史输入；没有则定性 | M1-04、M2-07 |
| A-POR-11 | `SKILL.md:157`；`references/risk-triggers.md:24,29`；`references/quant-risk-framework.md:35-42` | 三版回撤 / 压力表 | 删：统一为六列版 | M1-04 |
| A-POR-12 | `references/risk-triggers.md:41-54` | "Kill Conditions" 里没有 kill condition | 修：重写为带阈值的清单，或改名为"风险论点强化 / 弱化条件" | M1-04 |
| A-POR-13 | `SKILL.md:80`；`references/risk-triggers.md:7-18` | gate 的驱动清单与驱动表不一致 | 修：对齐 | M1-04 |
| A-POR-14 | `SKILL.md:112,132`；`references/exposure-framework.md:7-22` | 三套仪表维度（8 / 14 / 8） | 修：统一为 14 维（核心 8 维必填，其余条件） | M1-04 |
| A-POR-15 | `SKILL.md:31` 与 `SKILL.md:101` | 模式表与降级表关于价格新鲜度冲突 | 修：`candidate-review` 需要有日期的现价；价格过期则降级为 `watchlist-priority` | M1-04 |
| A-POR-16 | `references/data-inputs.md:47` | "避免重复计算"没有方法 | 修：同一发行人的 ADR / H 股 / A 股合并为一个经济暴露，用主上市价格与总股本；重复行标注 | M1-04 |
| A-POR-17 | `SKILL.md:142-144` | Score Summary 的维度未定义 | 修：用六维优先级评分卡 | M1-04 |
| A-POR-18 | `references/rebalance-watch.md:23,39` | trim-review 桶的定义与合规边界冲突 | 修：重写为"复核"，不含"换股" | M1-04 |

## A-TRD trade-plan-risk-manager（16）

| ID | 位置 | 问题 | 处置 | 任务 |
|---|---|---|---|---|
| A-TRD-01 | `SKILL.md:78,82-86`；`references/setup-quality.md:38-50` | 上游标签约束只在散文里，不在五个 gate 与 11 条 override 中 | 修：增加 gate（`tradable setup` ⇒ 上游 stance = `add-candidate`）；C5 检查 | M1-04、M1-08 |
| A-TRD-02 | `SKILL.md:107`；`references/risk-and-execution.md:66` | 时间止损两条相反规则（已复核：一处"不短于"、一处"不晚于"） | 设：时间止损必须绑定一个有日期的复核点；没有可核实的事件日历则封顶 `conditional setup`，并写明"在日历核实前无法设定时间止损" | M1-04 |
| A-TRD-03 | `references/risk-and-execution.md:43,44` 与 `:11` | 流动性检查依赖仓位大小，而技能禁止计算仓位 | 修：改为不依赖仓位的 ADV / 自由流通盘分档（建议：Deep ≥ 1 亿美元日均成交额、Adequate 2,000 万–1 亿、Thin 500 万–2,000 万、Impaired < 500 万；非美市场按当地货币等价） | M1-04 |
| A-TRD-04 | `SKILL.md:106`；`references/risk-and-execution.md:52` | 缺失流动性数据的后果不同（无封顶 vs 封顶 conditional） | 修：统一为封顶 `conditional setup` + 声明未计量 | M1-04 |
| A-TRD-05 | `references/setup-quality.md:7` | 0–3 评分卡不产出标签 | 设：保留为读数表（加 Score 列），不设总分；setup 读数由 gate 与 override 决定 | M1-04 |
| A-TRD-06 | `SKILL.md:134-136` | 模板没有 Score 列 | 修：增加 Score 列；保留 `Setup Quality` 替代 Score Summary 的例外 | M1-04 |
| A-TRD-07 | `references/scoring-standard.md:164` | 七个 domain read 有四个从不产出 | 删：缩减为三个；thesis 状态归 catalyst 的 post-event；plan violated 归 post-trade review | M1-03 |
| A-TRD-08 | `references/post-trade-review.md:17-25`；`SKILL.md:121`；`market-regime-monitor/SKILL.md:172` | 三套错误分类 | 修：统一为七类（thesis、timing、risk framing、execution、data-quality、regime、catalyst） | M1-04 |
| A-TRD-09 | `references/post-trade-review.md:29-40`；`SKILL.md:167` | post-trade 的交付物没有模板块；Process Score 的维度与量表未定义 | 块：增加条件块 `Post-Trade Review`，并定义 Process Score | M1-04 |
| A-TRD-10 | `SKILL.md:118` 与 `SKILL.md:15,86` | 工作流第 5 步与 Core Rule、gate 冲突 | 修：永不设定仓位大小，只用风险单位表达 | M1-04 |
| A-TRD-11 | `references/risk-and-execution.md:20-21,152` | 借券、期权流动性、implied move、slippage 没有来源 | 标：可用性矩阵写明；相关行改为条件行 | M1-04、M2-02、M2-07 |
| A-TRD-12 | `references/trigger-framework.md:13`；`SKILL.md:147` | 时间止损没有方法 | 修：默认绑定下一个有日期的证据点（申报日、事件日或复核日）；没有则 conditional | M1-04 |
| A-TRD-13 | `references/setup-quality.md:26` | 把 `event watch` 当作 setup 标签 | 删：移除（它属于标签的 contingency 维度） | M1-03 |
| A-TRD-14 | `references/risk-and-execution.md:46` | 跳空窗口未定义 | 修：近 60 个交易日内，跳空超过 1 个风险单位（或超过 2σ 日收益）的次数；≥ 3 次为"频繁" | M1-04 |
| A-TRD-15 | `references/risk-and-execution.md:67` | 从外部断言 regime 保质期 | 修：改为引用 regime 技能（见 A-REG-24） | M1-04 |
| A-TRD-16 | `references/risk-and-execution.md:32-37` | "Deep" 档要求无法获取的期权与借券可用性 | 修：Deep 只由 ADV 与自由流通盘定义 | M1-04 |

---

## 统计

| 技能 | 条数 | 主要任务 |
|---|---|---|
| 跨技能 | 3 | M1-06、M1-10、M1-12 |
| market-regime-monitor | 24 | M1-04（多数）、M2-07 |
| sector-industry-research | 16 | M1-04 |
| catalyst-event-monitor | 18 | M1-04 |
| portfolio-risk-monitor | 18 | M1-04 |
| trade-plan-risk-manager | 16 | M1-04 |
| 合计 | 95 | |
