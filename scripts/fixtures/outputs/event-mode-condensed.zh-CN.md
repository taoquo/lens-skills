# Fictitious Industries (FICT) —— 事件夹具产出

说明性夹具，不是真实观测：发行人、下方每一个来源与每一个数字都是为 scripts/validate_output.py 编造的。这里没有任何内容是研究。

## 结论

hold · conviction medium · evidence complete · event-dated · event Fictitious Industries Q4 FY26 results (fictional) on 2026-12-10
  | horizon 30d | review 2026-12-11 | binding constraint: CC-05

截至 2026-11-19 已归档的证据不支持在 2026-12-10 业绩发布前对 Fictitious Industries 采取行动：标签为 hold，确信度 medium，证据 complete，条件系于该事件。第一个原因是估值：四项估值检验全部完整运行，因此水平读数为 reasonable。第二个原因是事件本身：没有任何夹具来源公布隐含波动幅度，因此事件溢价无法测量。复盘到期 2026-12-11；若隐含波动幅度在 2026-12-10 收盘时高于 8%，观点将下调。事件之前的立场是暂定的。

## 各层读数

| 层 | 读数 | 状态 | 来源性质 | 上限 |
|---|---|---|---|---|
| 市场环境 | neutral | complete | this-run | none |
| 行业 | not run | skipped | — | none |
| 公司 | B | complete | this-run | none |
| 估值 | reasonable | complete | this-run | none |
| 催化剂 | soft catalyst | complete | this-run | contingency = event-dated |
| 组合 | not run | skipped | — | none |
| 交易计划 | not run | skipped | — | none |

## 估值四检验

| 检验 | 结论 | 状态 |
|---|---|---|
| T1 own history | 位于夹具估值带内 | Full |
| T2 rate-adjusted earnings yield | 利差高于夹具要求 | Full |
| T3 implied requirement | 高于夹具 WACC 基准 | Full |
| T4 cross-section | 两个虚构同业 | Full |

四项检验全部为 `Full`（该检验在全部输入上运行），因此汇总读数为 `reasonable`（水平既不苛刻也不宽松），估值层证据为 complete。

WACC 组件：无风险利率 4.2%，日期 2026-11-19；股权风险溢价（ERP）族为夹具隐含股权风险溢价，日期 2026-11-19；贝塔 1.05，来自 60 个月度观测的夹具回归；债务成本 5.5%；税率 21%；权重为 60% 股权与 40% 债务。低、基准与高 WACC 分别为 7.5%、8.3% 与 9.1%。

分母评级：Watch。桥接摘要：报告口径的滚动十二个月稀释每股收益为 4.10，正常化基数为 4.55，差额是 2026 财年第二季度的虚构一次性项目，由此得到正常化倍数 18.5 倍。

盈利质量触发计数：触发 2 项，均在虚构应计筛子中，低于 CC-15 的四项触发门槛。

## 核心数字校验

| 指标 | 值 | 单位 | 期间 | 来源 | 交叉核对 | 处理 |
|---|---:|---|---|---|---|---|
| Q3 FY26 diluted EPS | 1.05 | USD/share | Quarter to 2026-10-25 | S2 | 合计为滚动数字的四个季度中的最后一个 | Use with caveat |

## 来源池

| ID | 证据等级 | 发布方 | 定位链接 | 用于 |
|---|---|---|---|---|
| S1 | Tier 2 | Fictional Exchange Data | fixture://exchange/FICT/daily/2026-11-19 | regime, valuation.T2 |
| S2 | Tier 1 | Fictitious Industries | fixture://fict/ir/2026Q3-results | company.quality, core figures |
| S3 | Tier 2 | Fictional Index Service | fixture://index/FICT/multiples | valuation.T1, T3, T4 |
| S4 | Tier 3 | Fictional Broker Research | fixture://broker/FICT/event-preview | catalyst |

## 风险信号

- 没有任何夹具来源公布该事件的隐含波动幅度，因此事件溢价无法测量。状态：watch。能够消除它的证据是交易所文件给出的带日期隐含波动幅度。
- 分母评级为 Watch，因此水平措辞保持历史相对，正常化倍数承载该读数。

## 决策影响

标签为 `hold`（不行动），条件为 `event-dated`（系于有日期的事件）。催化剂是 `soft catalyst`（预期型事件，而非已归档的承诺），它设定条件；隐含波动幅度无法测量，因此该事件无法支撑建设性立场：`CC-05`（该事件自身的上限）。复盘日是事件次日。

## 什么会改变观点

- 隐含波动幅度在 2026-12-10 收盘时高于 8% 将下调观点。它检验 catalyst 与 CC-05。
- Q4 FY26 稀释每股收益在发布后五日内低于 USD 0.95 将下调观点。它检验 company.quality。
- 利率调整后的盈利收益率利差在 2026-12-24 前高于 3 个百分点将上调观点。它检验 valuation.T2。

## 数据时效性

| 数据 | 值 | 基准日 | 发布日 | 抓取时间 | 来源 | 时效等级 | 来源性质 |
|---|---|---|---|---|---|---|---|
| FICT closing price | USD 62.40 | 2026-11-19 | 2026-11-19 | 2026-11-24 | S1 | Fresh | estimated |
| Q3 FY26 diluted EPS | USD 1.05 | 2026-10-25 | 2026-11-17 | 2026-11-24 | S2 | Lagged | estimated |
| Real-yield series | 260 observations | 2026-11-19 | 2026-11-19 | 2026-11-24 | S1 | Fresh | estimated |
| Implied move on the event | not available | — | event 2026-12-10 | 2026-11-24 | S4 | Undated | illustrative |

## 证据来源

- S1 — Fictional Exchange Data, FICT daily price and real-yield file, fixture://exchange/FICT/daily/2026-11-19
- S2 — Fictitious Industries, Q3 FY26 results release, fixture://fict/ir/2026Q3-results
- S3 — Fictional Index Service, FICT trailing multiple history and peer file, fixture://index/FICT/multiples
- S4 — Fictional Broker Research, FICT event preview note, fixture://broker/FICT/event-preview

## 免责声明

本报告为公开市场研究，仅供参考，不构成投资建议。
