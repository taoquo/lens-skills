# 附录 B：新示例的验收清单（40 项）

配套文件：[implementation-plan.md](implementation-plan.md)（第 9 节是示例设计）。

**来源。** 对现有七个案例（六个 v0.9、一个 v0.13）与两个 builder 的逐项审计。旧案例全部删除，
所以这些发现转化为新链路案例的验收条件：每一项都是"旧案例在这里做错了"。

`validate_output.py` 能机检的项标 **[机检]**；其余在 M3-02 的 review 中人工核对。

---

## 结构与标签

| ID | 验收条件 |
|---|---|
| B-01 | 版本标签等于 `VERSION` **[机检]** |
| B-02 | 六个必填块以标题形式存在、顺序正确；文档以 Disclaimer 结束，其后没有内容 **[机检]** |
| B-03 | 一个名称一个标签；组合层的读数不出现在"Label"字段 |
| B-04 | 标签用新多维格式，含 horizon、review、binding constraint **[机检]** |
| B-05 | 没有非标签词充当标签（旧案例里的 `Rating HOLD`、把 risk-concentrated 放在 Label 字段） |
| B-06 | 没有处方性语言（买入 / 卖出 / 换仓 / 仓位大小 / 对冲） |
| B-07 | 出现 Score Summary 当且仅当有 0–3 评分卡；总分有表支撑 **[机检]** |

## 来源与数字

| ID | 验收条件 |
|---|---|
| B-08 | 来源池每条有 ID、层级、as_of、published_at、retrieved_at、定位符、Used in；正文引用可解析 **[机检]** |
| B-09 | 每个决定性数字在 Data Freshness 有行，三个时间戳齐全 **[机检]** |
| B-10 | 新鲜度只用五个等级；Treatment 只出现在核心数字核对表 **[机检]** |
| B-11 | 用户提供的输入标 `user-provided`，不评为 `Fresh` |
| B-12 | 模型输出不评为 `Fresh`；`Unavailable` 只用于"查过且没有" |
| B-13 | provenance 取值合法；`illustrative` 行不携带 `Fresh` / `Lagged`，且有横幅 **[机检]** |
| B-14 | 共识数字有 consensus_date、contributors、30/90 天修正、离散度；否则不做 beat / miss 比较 **[机检]** |
| B-15 | 财年结束日不是 12 月时写明 |
| B-16 | 跨层数字一致：同一数字在所有层只有一个值与一个 as_of（旧案例里 2.88% 有两个日期、17x 与 16.7x 并存） |
| B-17 | 期间不混用：价格日与 EPS 期末不合并成一个 as_of |

## 估值

| ID | 验收条件 |
|---|---|
| B-18 | 四检验表每行有 verdict 与 Full / Partial / Missing；汇总与 Full 的数量一致 **[机检]** |
| B-19 | T3 ≠ Missing 时有 WACC 组件表，且 WACC 能由组件复算（含税率；旧案例的 9.0% 需要未声明的税盾） |
| B-20 | T2 给出所需利差基准与 g*，或明确说明为何不可解（旧案例的头条 "3.1pp" 没有基准，方向其实是反的） |
| B-21 | 分母评级与 bridge：Watch ⇒ 有 bridge 摘要与归一化倍数；Unverified ⇒ T1–T3 不用 TTM **[机检]** |
| B-22 | 出现 cheap / expensive 时满足对称门槛 **[机检]** |
| B-23 | 带图：图注写实际窗口观测数；诊断齐全（有效样本量、单段钉住区间、带宽分位、EPS/PE 分解） |
| B-24 | 分母评级为 Watch 时有归一化第二带 |

## 触发器与红旗

| ID | 验收条件 |
|---|---|
| B-25 | 2–4 条触发器，每条有 metric、threshold、window、direction、tests；至少一条测 binding constraint **[机检]** |
| B-26 | 没有"数据获取型"触发器（"补齐真实利率序列"不是触发器） |
| B-27 | 红旗有状态（Confirmed / Suspected / Watch）、证据与解除条件 |
| B-28 | 红队触发条件成立时有红队记录 **[机检]** |

## 日志与校准

| ID | 验收条件 |
|---|---|
| B-29 | 状态卡通过 schema 校验与 validate_output **[机检]** |
| B-30 | 状态卡含 review 结论；calibration 行由 lens_log 派生（两行示例） |
| B-31 | 复核日期与节奏来自 review cadence |

## 构建

| ID | 验收条件 |
|---|---|
| B-32 | builder 不含手敲的财务数字；HTML 表格数字可追溯到状态卡 / band CSV **[机检]** |
| B-33 | 图由 Folio drawing 生成并通过 verify-drawing-host |
| B-34 | README 覆盖表六行指向同一案例；PDF / PNG 存在 **[机检]** |
| B-35 | 只有一个案例；不存在跨案例矛盾 |
| B-36 | 链路各层的签名表齐全：regime 两轴、sector 周期与 peer、company 评分与四检验、catalyst 评分卡与情景树、portfolio 集中度、trade plan setup quality |
| B-37 | 每层的边界在状态卡与文档中一致 **[机检]** |
| B-38 | 链式 provenance：下游层引用的上游读数标明来源与日期 |
| B-39 | 数字可复算：WACC、所需利差、g*、反向 DCF、带、分解都能由 lens_calc 重算 |
| B-40 | 示例数据来源的许可允许提交，或明确标 `illustrative` |

---

## 旧案例的三个"结构性"教训（新案例必须正面解决）

1. **所有数字都是手敲的。** 两个 builder 里手写了每一个财务数字、每一条 Data Freshness 行、每一个评分。
   新案例的数字只能来自状态卡与 lens_calc（B-32、B-39）。
2. **同一个标的、同一天，七份互相矛盾。** 三个估值读数、两个标签、两个真实利率日期、两套反向 DCF 基数。
   一个状态卡从结构上消除这类矛盾（B-16、B-35）。
3. **图注与数据不符。** "750 observations ending at each date" 对前两个绘图点不成立（只有 653 与 721 个观测）；
   上沿连续 432 天恒定；0.5th percentile 由两天的 15.0 地板决定。新案例的图注由诊断数据生成（B-23）。
