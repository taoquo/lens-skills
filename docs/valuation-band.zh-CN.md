# 历史估值带使用教程

[English](valuation-band.md)

历史估值带只回答一个问题：**当前估值倍数处在公司自身历史的什么位置？** 它是估值层的
上下文图表和交叉校验，不是预测、目标价、均值回归概率，也不是买入/卖出信号。

方法定义在
[`equity-research/references/valuation-band.md`](../equity-research/references/valuation-band.md)，
按七个阶段的生产流程组织：标的与可比性、盈利、市值、配对、窗口与参考线、汇总、读图。本教程
覆盖数据口径、采集密度、仓库内的零依赖绘图脚本，以及如何读图。NVIDIA 完整案例见
[`examples/lens-v019-chain-nvda.html`](../examples/lens-v019-chain-nvda.html)（中文版
[`examples/lens-v019-chain-nvda.zh-CN.html`](../examples/lens-v019-chain-nvda.zh-CN.html)），对应序列是
`examples/data/chain-nvda-band.csv`。

## 1. 什么时候用

同时满足以下条件时，才使用 PE(TTM) 估值带：

- 归母 TTM 净利润为正，且在整个窗口内可比。
- 至少有 750 个日度观测的历史（约三年）；优先 1,250 个（约五年）或一个完整周期。
- 窗口内业务结构、会计政策和股本没有发生结构性变化。如果发生了，只用变化后的区间，
  并在输出中说明。
- 有带日期的价格或市值序列，并能说明 TTM 分母的口径。

不要对未盈利公司、负利润公司、银行和保险（改用 P/B 对 ROE，或 P/EV）、没有正常化利润的
周期顶点、以及分母在窗口内不可比的公司使用 PE 估值带。遇到这些情况，应切换到合适的方法，
而不是硬画一条带。

估值带也不是独立标签。它可以作为交叉校验，支持 `undemanding`、`reasonable` 或
`demanding`；没有隐含变量求解和盈利质量筛子，它不能单独得出 `priced for perfection` 或
`not solvable`，也不能单独支持 `add-candidate`、`trim-review` 或任何行动立场。

同一套构造服务三类标的。单一公司的总市值 PE(TTM) 是四项检验的 T1，归 `equity-research`；
行业篮子（成分市值之和 ÷ 成分 TTM 利润之和）是 `sector-industry-research` 的上下文，按同样
方法构建的指数是 `market-regime-monitor` 的估值拥挤度上下文。行业或指数带不是公司的 T1，
也不是 T4 横截面：T4 是公司与一组明确的同业比较，行业 ETF 或指数倍数不能替代。汇总方法见
2.5 节。

## 2. 数据口径

### 2.1 CSV 格式

脚本接受三种输入。第一种是现成的 PE 序列：

```csv
date,pe
2026-11-20,13.37
2026-11-23,17.73
2026-11-24,16.67
```

第二种是市值和 TTM 归母净利润，脚本计算 `PE = market_cap / ttm_net_profit`：

```csv
date,market_cap,ttm_net_profit
2026-11-20,2990000000000,224000000000
2026-11-23,3966000000000,224000000000
2026-11-24,3740000000000,224000000000
```

第三种是价格加上当日已知的盈利，脚本计算 `PE = price / ttm_eps`，并检查知悉日期（数字为示例）：

```csv
date,price,ttm_eps,published_at
2026-11-20,133.70,10.00,2026-11-19
2026-11-23,177.30,10.00,2026-11-19
2026-11-24,166.70,10.00,2026-11-19
```

`ttm_ni` 加 `shares` 可以替代 `ttm_eps`，`known_at` 可以替代 `published_at`。文件同时带 `pe`、价格、
盈利和知悉日期时（`scripts/lens_data.py pit` 的输出就是这种），图仍按 `pe` 列绘制，知悉日期照常检查。

规则：

- `PE(TTM) = 总市值 / TTM 归母净利润`。
- 用**总市值**和总股本，不用自由流通市值。A+H 或 B 股结构要包含全部股份类别。
- `TTM = 当年累计 + 上年全年 - 上年同期累计`。分母切换用**公告日**，不是报告期末。
  回测使用当时最初披露的数字，不用后来的重述。
- 每个日期配当日的未复权收盘价。前复权或按今日口径重述的价格序列不是时点序列，规则见
  `references/market-data-feeds.md`。
- 固定单一窗口的一个分位数只是描述性读数；估值带检验是每个日期与截至该日的窗口比较。
- 标注 reported 与 adjusted；A 股另算一条扣非归母净利润序列，并报告两者差距。
- 同一条估值带里不能混用 reported 和 adjusted。
- 供应商 PE 序列属于 Tier 3 证据。能对回 filings 就对回；否则确信度封顶 `medium`。
- `as_of`、`published_at`、`retrieved_at` 分开记录。
- 知悉日期是 `published_at` 或 `known_at`。盈利披露晚于价格日期的行属于前视错误：脚本丢弃该行，
  并在 stderr 和诊断 JSON 里计数。带 `status` 列且不是 `ok` 的行同样被丢弃并计数。

日期支持 `YYYY-MM-DD`、`YYYY/MM/DD`、`YYYYMMDD`。缺失、非数字、零或负 PE 的行会被跳过，
并在 stderr 计数。

### 2.2 用抓取工具生成序列

`scripts/lens_data.py pit` 从 `sec-companyfacts` 快照和价格文件重建 point-in-time PE 序列：
每个价格日期都配上当日已经公开的盈利和股本。

```bash
LENS_CONTACT=research@example.org python3 -I scripts/lens_data.py fetch sec-companyfacts --param cik=0001045810
python3 -I scripts/lens_data.py pit \
  --facts data/snapshots/sec-companyfacts/<snapshot>.json \
  --prices nvda-close.csv \
  --ni-tag us-gaap:NetIncomeLoss \
  --output nvda-pit.csv
python3 scripts/pe_band_chart.py --input nvda-pit.csv --output nvda-pe-band.svg \
  --diagnostics nvda-pe-band.diagnostics.json
```

`LENS_CONTACT` 要换成真实的联系地址：SEC 要求 User-Agent 带联系方式，没有它工具会拒绝抓取。
快照路径是 `fetch` 输出的 envelope 里的 `snapshot` 字段。envelope、退出码和快照规则见
`references/market-data-feeds.md`。

计算方式：

1. **单季。** 期间长度在 80–100 天的 duration 事实就是一个季度。更长的年初至今事实，用同一个
   起点的上一条年初至今事实相减得到单季，前提是上一条的期末早 80–100 天。链条有缺口，该季度
   记为缺失。超过 100 天的季度（如零售业 16 周的财季）不会被识别，该行报缺失，不做猜测。
2. **当时可知。** 只有 `filed` 日期不晚于价格日期的事实才计入。重述是同一期间的第二条事实；
   在它披露之前用的是原数字，所以今天重建与当时重建得到同一行。
3. **TTM。** 价格日期已知的最近四个连续季度。不足四个，该行记为 `missing:ttm`。
4. **股本。** `dei:EntityCommonStockSharesOutstanding` 是每份申报封面上的股数，是时点数，用作
   市值股本。发行人从未披露这个标签时，工具退回
   `us-gaap:WeightedAverageNumberOfDilutedSharesOutstanding`，并在 `basis` 里写
   `shares=weighted-average-diluted-fallback`；那是期间加权平均，属于 EPS 分母，用它算出的行
   不是市值口径的倍数。
5. **PE。** `--pe-method market-cap`（默认）：`PE = 价格 × 股本 / TTM 净利润`。
   `--pe-method eps`：`PE = 价格 / TTM 摊薄 EPS`，TTM EPS 是四个季度的
   `us-gaap:EarningsPerShareDiluted` 之和，每个季度各用自己期间的加权平均。窗口内股本变动时，
   两种方法会有差异。
6. **股本口径。** 相邻两次申报的封面股数变化达到 1.5 倍时，工具在上一条股数的封面日期与下一条
   股数的申报日期之间，寻找单日价格变动约为其倒数的交易日。找到就是一次拆股：比例取股数跳变
   并吸附到常见拆股比例（2:1、3:2、10:1 等），拆股之前申报的股数或 EPS，在价格跳变日之后的行
   上按该比例重述，使价格与股本同一口径，`basis` 会写明这次拆股。找不到对应价格变动的跳变
   （增发，或价格序列本身已经复权，都会这样）会让所有用到下一条股数之前申报数字的行记为
   `basis_unverified`，不带倍数；单日价格跌去一半以上、而快照里没有该日之后申报的股数时同样
   处理。`--splits DATE:RATIO` 声明一次拆股，`--splits none` 声明没有拆股；`--price-basis
   adjusted` 表示价格已经按快照里的全部拆股复权。

输出列为 `date,price,ttm_ni,shares,ttm_eps,pe,known_at,status,basis,fact_ids`。

- `known_at` 是所用事实中最晚的 `filed` 日期，即该行可以算出来的日子。
- `status` 为 `ok`、`missing:ttm`、`missing:shares`、`missing:eps`、`non-positive-earnings`
  或 `basis_unverified`。只有 `ok` 的行带倍数；绘图脚本丢弃其余行并计数。
- `basis` 写明标签、方法、数字被重述所依据的拆股，以及传入 `--price-source` 时的价格记录；`fact_ids`
  列出每条所用事实的 `concept|start|end|filed|accession`。
- 输出的 JSON 摘要在 `splits` 里列出拆股，在 `basis_unverified` 里给出因口径无法确认而没有
  倍数的行数。
- 市值法下 `ttm_eps` 是 `ttm_ni / shares`，是派生值，不是披露的 EPS。

价格文件是 `date,close`，用未复权收盘价。`--as-of` 限定重建的截止日，`--cik` 校验发行人。
缺失的序列不做估算，行内写明原因。

厂商日线收盘价是 Tier 3，只有通过双源一致性检查才能替代交易所收盘价。两个厂商 K 线数据源
默认关闭，所以每次抓取都是带 `--allow-disabled` 的本地快照运行，载荷不离开本机。

```bash
python3 -I scripts/lens_data.py fetch vendor-eastmoney-kline --allow-disabled \
  --param secid=105.NVDA --param klt=101 --param fqt=0 --param beg=20210827 --param end=20260827
python3 -I scripts/lens_data.py fetch vendor-tencent-kline --allow-disabled \
  --param symbol=usNVDA.OQ --param beg=2021-08-27 --param end=2026-08-27 --param count=2000
python3 -I scripts/price_feed_check.py \
  --primary data/snapshots/vendor-eastmoney-kline/<snapshot>.json \
  --secondary data/snapshots/vendor-tencent-kline/<snapshot>.json \
  --symbol NVDA --start 2021-08-27 --end 2026-08-27 \
  --splits 2024-06-10:10 --output nvda-close.csv
```

`scripts/price_feed_check.py` 比对两份快照的日期与收盘价，只有在没有任何检查失败时才写出价格文件。
它会打印 `price-source` 的取值，传给 `pit --price-source`，工具就会把数据源和快照摘要写进
每一行的 `basis`。检查项以及它们不能证明什么，见 `references/market-data-feeds.md` 的
`Two-Source Fidelity Check`。

用这种价格构建的带是 Tier 3：价格标注 provenance `vendor-derived`，确信度封顶 `medium`，
这条带本身不能支撑 action stance。

`--ni-tag` 传承担归母净利润的标签，美国发行人用 `us-gaap:NetIncomeLoss`。`us-gaap:ProfitLoss`
含少数股东损益；当发行人披露了 `us-gaap:NetIncomeLossAttributableToNoncontrollingInterest`
而传入的是 `ProfitLoss` 时，工具会警告分母不是归母口径。

### 2.3 采集密度

采集密度决定窗口的含义。每一行是一条序列。

| 项目 | 密度 | 规则 | 记录 |
|---|---|---|---|
| 单季度归母净利润 | 每家公司每季度一个值 | 披露的单季，或同起点的两个累计值相减：Q1 = 一季报累计，Q2 = 半年报 − Q1，Q3 = 三季报 − 半年报，Q4 = 年报 − 三季报 | 期间起止、`published_at`、申报标识、披露值 |
| 季度重述 | 每次重述一个值 | 自其 `published_at` 起替换原值 | 两个数字和两个日期 |
| 业绩快报、给出具体数字的业绩预告 | 每次公告一个值 | 不进入 TTM；用到它的临时序列在正式报告披露前标为 `estimated` | 该数字、日期，以及后来的披露值 |
| TTM 净利润 | 每个市值日期重算 | `published_at` 不晚于该日的最近四个连续季度 | `known_at`，即四个季度中最晚的 `published_at` |
| 扣非归母净利润 | 每季度一个值 | 在扣非序列上做同样的推导 | 同样的字段 |
| 收盘价 | 每个交易日一个值 | 未复权收盘价；不做前复权 | 日期、收盘价、来源及其层级 |
| 总股本 | 每次披露一个值 | 当日已知的封面或期末全部类别股数 | 股数、其时点日期、其 `published_at` |
| 总市值 | 每个交易日一个值 | 当日收盘价 × 当日总股本，同一股本口径 | 日期、市值 |
| 交易日历 | 每个交易日 | 交易所日历；不插值 | 所用日历 |
| 篮子成分 | 每次指数调整，或固定 | 时点名单或固定名单，须说明 | 生效日期、来源 |
| 成分汇总 | 每个交易日一个值 | 两个加总使用同一批成分 | 纳入的成分、缺失的成分 |

窗口按观测数计，所以采样频率决定它对应多长的日历时间。一年约 245 个交易日、约 52 周。

| 日历窗口 | 日度观测 | 周度观测 | 能否达到 250 个观测的画带下限 |
|---|---:|---:|---|
| 一年 | 约 250 | 约 52 | 日度刚到下限；周度不行 |
| 三年 | 约 750 | 约 156 | 日度可以；周度不行 |
| 五年 | 约 1,250 | 约 260 | 日度可以；周度刚到下限 |
| 八年 | 约 2,000 | 约 416 | 日度可以；周度可以 |

750 个观测的标准是日度口径。周度序列撑不起三年带：约 156 个观测低于下限，所以周度带至少需要五年（`--window 260`），并且必须说明。`--window 750` 和 `--slope-window 250` 的默认值也是日度口径；周度序列的斜率窗口设为约 52，即每半段一年。窗口不是越长越好：窗口若回溯到另一个盈利或利率环境，比较的就是另一个标的，所以要说明窗口覆盖了什么。

### 2.4 配对：按当日已知口径，和按期间对齐口径

可作为信号依据的序列，每个日期配当日已经公开的 TTM。一个季度在其 `published_at` 进入 TTM，不是在其期末。季度末到披露之间，倍数仍然用上一个 TTM，切换发生在披露日。A 股的披露期限是年报和一季报 4 月 30 日、半年报 8 月 31 日、三季报 10 月 31 日，所以每个期末之后的临时段最长四个月。

有些做法把一个季度内的每个日期都除以以该季度为末的 TTM，等报告出来后再重算这一段。这种按期间对齐的口径，把倍数与它所属季度的盈利对应，抹掉了披露日的台阶，但它用到了那些日期尚未公开的数字。把它标为 `restated, not point-in-time`，与按已知口径的序列并列保存，不从它读百分位、带位置或回测。

脚本只在 2.1 节的「价格 + 盈利」格式下检查知悉日期。`date,pe` 或 `date,market_cap,ttm_net_profit` 形式的按期间对齐文件没有知悉日期可查，标注只能由你来保证；「价格 + 盈利」格式的按期间对齐文件，其重述行会被当作前视错误丢弃，这是正确的结果。

### 2.5 汇总行业或指数

`PE(t) = Σ market_cap_i(t) / Σ TTM_i(t)`，对成分 `i` 求和，每个成分配自己的按已知口径 TTM。两个加总先逐个成分算、再相除；成分的 PE 不做平均。把加总结果写成 `date,market_cap,ttm_net_profit` 文件交给脚本。

- 成分：时点名单（每个日期当时的指数成分），或固定名单（用今天的成分回溯）。须说明用的是哪一种。固定名单带幸存者偏差，只能作描述。
- 一个成分在某个日期要么同时进入两个加总，要么都不进。当日 TTM 尚未可知的成分，两个加总都不进。加总利润为零或为负时，倍数不可用。
- 权重：不做加权。加总之比不等于指数编制机构发布的成分 PE 市值加权平均，后者才是 `market-regime-monitor` 所说的 `Index PE(TTM)`。两者是不同的数字，一条序列只用一种构造。
- 证据：成分盈利是来自 filings 的 Tier 1，成分市值的层级按 Stage 3 的价格规则。供应商现成的行业或指数 PE 是 Tier 3，且通常是另一种构造；只作交叉校验。
- 汇总带是标的所属层的上下文，不是公司的 T1，也不能支撑公司标签。

## 3. 快速开始

脚本只依赖 Python 3.9+ 标准库。在仓库根目录运行：

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/chain-nvda-band.csv \
  --output nvda-pe-band.svg \
  --table-output nvda-pe-band.csv \
  --summary-json nvda-pe-band.json \
  --diagnostics nvda-pe-band.diagnostics.json
```

输出：

- `nvda-pe-band.svg`：自包含图表，含 PE 线、滚动带、最新点标记和页脚。
- `nvda-pe-band.csv`：可选的 `date,pe,lower,middle,upper,percentile` 表，也是无法渲染图表时的
  表格回退。
- `nvda-pe-band.json`：可选的最新观测摘要，含当前 PE、带值、百分位、斜率、窗口和观测数。
- `nvda-pe-band.diagnostics.json`：可选的窗口诊断，含窗口有效样本量、某条带边最长的不动区间、
  带宽度百分位和 EPS/PE 分解。

命令还会打印一行摘要：

```text
Latest: 2026-08-27 PE 43.55 | lower 36.0062 | mid 45.1696 | upper 59.6292 | percentile 44.27 | slope rising | window 750 | observations 1255
```

用浏览器打开 SVG，或嵌入 HTML/PDF 交付物。图表必需元素见
`valuation-band.md` 的 Figure Contract。

仓库里的案例走 Folio 排版路径，而不是这张脚本图。案例 HTML 里放
`<figure data-folio-diagram-slot="chain-band">` 槽位，Folio 的 `embed-drawing` 填入的
`line-chart` fixture 由 `tools/examples/build_chain_case.py` 从仓库跟踪的序列生成，写到
`reports/chain-nvda-band-folio.json`（已 gitignore）。该路径会生成可见的无障碍数据表、宿主适配
记录和最终字号检查。无依赖脚本仍是独立图表的回退方案，并负责逐日带值表。

## 4. 参数

| 参数 | 默认值 | 含义 |
|---|---|---|
| `--input` | 必填 | CSV 路径：`date,pe`；`date,market_cap,ttm_net_profit`；或 `date,price,ttm_eps,published_at` |
| `--normalized-input` | 无 | 可选的第二个 CSV，日期与 `--input` 相同，倍数基于正常化盈利 |
| `--diagnostics` | 无 | 可选的 JSON，含窗口有效样本量、最长钉住区间、带宽度百分位和 EPS/PE 分解 |
| `--output` | `pe-band.svg` | SVG 输出路径 |
| `--table-output` | 无 | 可选的逐日带值 CSV |
| `--summary-json` | 无 | 可选的最新观测 JSON 摘要 |
| `--real-yield-input` | 无 | 可选的 `date,real_yield` CSV，用于利率调整后的盈利收益率价差 |
| `--yield-col` | `real_yield` | 实际收益率列名 |
| `--spread-table-output` | 无 | 可选的 `date,earnings_yield,real_yield,spread` CSV |
| `--date-col` | `date` | 日期列名 |
| `--pe-col` | `pe` | PE 列名 |
| `--market-cap-col` | `market_cap` | 没有 `pe` 时使用的市值列 |
| `--profit-col` | `ttm_net_profit` | 没有 `pe` 时使用的 TTM 利润列 |
| `--price-col` | `price` | 价格列，与盈利和知悉日期一起使用 |
| `--eps-col` | `ttm_eps` | TTM EPS 列；也可以用 `ttm_ni` 加 `shares` |
| `--published-col` | `published_at` | 知悉日期列；也接受 `known_at` |
| `--window` | `750` | 滚动窗口的观测数 |
| `--min-obs` | `250` | 开始画带所需的最小观测数 |
| `--method` | `percentile` | `percentile` 或 `mean` |
| `--lower` / `--upper` | `20` / `80` | 百分位法的上下轨；P20/P80 是 60% 中枢区间 |
| `--k` | `1.0` | 均值法的标准差倍数 |
| `--slope-window` | `250` | 斜率比较两半各自的观测数 |
| `--width` / `--height` | `960` / `520` | SVG viewBox 尺寸，均有下限 |
| `--title` | `PE(TTM) Band` | 图表标题 |
| `--subtitle` | 空 | 代码、窗口、数据日期、分母口径 |
| `--source` | 空 | 页脚来源 |
| `--note` | 滚动带声明 | 页脚第二行 |

68% 中枢区间用 P16/P84，并明确报告实际覆盖率。P20/P80 不是 68% 区间。均值法要注意原始 PE
右偏；必须说明 `k` 和经验覆盖率，原始 μ ± kσ 只能作为视觉交叉校验，优先用 log-PE 复核。

`--method mean --k 1` 画出很多实践者使用的三条参考线：滚动窗口的均值、均值加一个标准差、
均值减一个标准差。它们是全样本图里固定参考线的滚动版本；固定的全样本版本属于
`all-history descriptive`（第 5 节）。必须说明 `k` 和实际覆盖率；正态分布下 68.27%（一个
标准差）和 95.45%（两个标准差）描述的是正态样本，不是 PE 样本。

这些参数只适用于 `scripts/pe_band_chart.py`。Folio 图表的画布宽度固定 960，高度 400–720
（步长 4）；折线图与柱状图都是类别上限 12、序列上限 3。案例如何在预算内装下带，见第 9 节。

## 5. 带的计算方式

对每个日期 `t` 和滚动窗口 `W`：

1. 只取 `[t-W, t]` 内的观测，未来数据不进入计算。
2. 对样本排序。
3. 百分位法：下轨 = P20，中轨 = P50，上轨 = P80。当前百分位是样本中小于等于当前 PE 的比例。
4. 均值法：中轨 = 均值，下轨 = `max(0, 均值 - k * 标准差)`，上轨 = `均值 + k * 标准差`。
5. 斜率：比较最近 `slope-window` 个观测的中位数与前一段同长度观测的中位数；以 2% 为阈值，
   输出 `rising`、`falling` 或 `flat`。

观测数达到 `min-obs` 后开始画带。预热期使用文件开始以来已有的观测；达到 `window` 后才是
完整的滚动窗口。因此页脚写的是 `window ≤ N obs`。如果希望从第一个带点开始就是完整窗口，
把 `--min-obs` 设为与 `--window` 相同。页脚还会写 `latest window M obs`，即最新日期的带实际
用到的观测数。

用全样本均值和标准差横跨整段历史，会引入未来信息。它可以作为 `all-history descriptive`
参考，但必须单独标注，不能用于百分位或信号。

两项检查决定均值线能承担多少分量。分布检查把窗口内的倍数按等宽分箱，频数与同均值、同标准差
的正态曲线比较；长右尾、第二个峰或很长的平坦段说明样本不是正态。实际覆盖率是
`--table-output` CSV 里最新窗口各行中 `pe` 落在末行 `lower` 与 `upper` 之间的比例。P20/P80
按构造约为 60%，均值法则是样本实际给出的比例。

## 6. 怎么读

至少报告五个读数，而不是一个：

| 读法 | 报告什么 | 为什么重要 |
|---|---|---|
| 位置 | 当前 PE 对当前下轨、中轨、上轨 | 说明价格在带内的位置，但不说明中轨是否稳定 |
| 百分位 | 窗口内小于等于当前 PE 的比例 | 不假设正态，但仍依赖窗口选择 |
| 斜率 | 最近 1–2 年滚动中位数的方向和幅度 | 中轨下移会让同一个绝对倍数看起来更便宜 |
| 环境 | 盈利趋势、利率/ERP、结构性变化 | 盈利下行的低倍数、或高利率环境下的低倍数，不等于便宜 |
| 分解 | 把价格变动拆成 EPS(TTM) 贡献和倍数贡献 | EPS 持平而价格上涨是重估；EPS 上升而倍数下降是杀估值 |
| 样本质量 | 窗口的有效样本量，以及某条带边最长的不动区间 | 带边被某一簇历史值钉住、或窗口内不同取值远少于行数时，带比它的观测数看起来更薄 |

三条规则让位置读数保持诚实：

- 带内是「与标的自身窗口一致」。高于上轨或低于下轨，说明这个位置在窗口里有多罕见；这是对样本的陈述，不是预测，也不是均值回归概率。
- 位置可以持续。倍数可以在下轨附近停留数年，同时窗口不断换血，所以带不判断拐点。
- 倍数有两个变量。利润下行时的低倍数，可能是倍数不变而价格下跌，所以把低位置读成便宜之前先检查分母。

分解在对数口径下是恒等式：
`log(价格) = log(EPS) + log(PE)`。用与估值带相同的窗口报告
哪一项主导。若倍数主导，变动来自折现率、仓位或情绪；若 EPS 主导，先跑盈利质量筛子，
再把它算作基本面改善。输入带价格和盈利时，`--diagnostics` 在 `eps_pe_decomposition` 里给出
最新窗口的分解。

分解比较的是最新窗口的首行和末行，按它们存储的样子计算。输入带有 `lens_data.py pit` 的 `basis`
列、且两端之间发生过拆股时，两端处在不同股本口径上：结果的 `consistent` 为 `false`，
`basis_ratio` 给出两个口径之间的倍数，`dominant` 为 `inconsistent`，脚本同时在 stderr 提示，
`restated` 给出把起点行换算到终点行口径后的同一分解。仓库跟踪的序列在 2024-08-28 一起切换了
价格、股本和 EPS 的口径，按存储值读出的是价格 −22.5%、EPS +91.5%；`restated` 给出价格 +675.0%、
EPS +1,814.6%，案例报告的就是这一组。倍数变动 −59.5% 两种口径下相同。输入没有 `basis` 列时
无法检查，报告价格和 EPS 两项之前要自己把窗口起点换算到同一口径。

`--diagnostics` 同时给出样本质量读数。`effective_sample` 是最新窗口内不同 PE 值的个数；长期
不变的序列，不同取值会远少于行数。某条带边连续 `max(20, window / 10)` 个观测以上不动时，
`pinned_segment` 为真，`longest_constant_run` 给出该区间的起止日期和取值。被钉住的带边由仍在
窗口内的某一簇历史值决定，不是当前信息：仓库跟踪的序列里，下轨在 431 个观测里停在 36.01x
（2024-12-26 至 2026-08-27），因为整个区间内 P20 位置上是同样的两个观测（2024-04-12 和
2024-11-18），而进出窗口的值都高于它们；同期倍数本身在 34.8x 到 76.6x 之间波动。钉住的带边要
和位置读数一起报告；它不改变带，也不是信号。

把结果映射到五种估值读数之一：`undemanding`、`reasonable`、`demanding`、
`priced for perfection`、`not solvable`。估值带可以作为前三者的交叉校验；后两者必须依赖
隐含变量求解和盈利质量筛子。

在把低带位称为便宜、或把高带位称为昂贵之前，先跑分母检查：

- TTM 盈利质量：OCF/NI、应计比率、应收和存货对收入、研发资本化、经常性一次性项目。
- A 股：非经常性损益、政府补贴、资产处置、投资收益。
- 周期品：用中周期利润，不用峰值 TTM。周期顶部的低 PE 是警告，不是便宜。
- 门槛是对称的：周期底部的高 PE 是警告，不是「昂贵」。方法文件的闸门在未验证或峰值盈利上收回「便宜」，在未验证或谷底盈利上收回「昂贵」。
- TTM 利润为零或为负：PE 没有定义，切换方法并把 PE 带标为 unavailable。

还要把估值带与盈利趋势、10 年期收益率或股权风险溢价配对。PE 带不是利率调整后的估值。

## 7. 估值带只是四项检验之一

估值带回答的是四项估值检验中的 T1：倍数处在公司自身历史的什么位置。它单独回答不了
「估值高不高」，因为它把利率环境和盈利周期都固定住了。其余三项检验定义在
[`equity-research/references/valuation-read.md`](../equity-research/references/valuation-read.md)：

| 检验 | 问题 | 本仓库的支持 |
|---|---|---|
| T1 自身历史 | 倍数在自身历史分布中的位置？ | 上文估值带，以及 `scripts/pe_band_chart.py` |
| T2 利率调整 | 盈利收益率是否高于实际无风险利率，价差是否覆盖风险溢价？ | `--real-yield-input`；脚本给出水平值，匹配日期足够时还给出价差百分位。要求利差为再杠杆 beta 乘以 `references/cost-of-capital.md` 中的 ERP，再减去预期实际增长 |
| T3 隐含要求 | 当前价格要求多少增长？ | `references/implied-expectations.md` 的反向 DCF，WACC 按 `references/cost-of-capital.md` 构造 |
| T4 横截面 | 相对一组明确的同业和全市场是否偏低？ | 没有工具；同业表遵循 `sector-industry-research/references/peer-comparison.md` 的 `Peer-Set Protocol` |

利率调整后的价差：

```text
盈利收益率(%) = 100 / PE(TTM)，基于正常化盈利
价差(pp)      = 盈利收益率 - 10 年期实际国债收益率
缺口(pp)      = 价差 - (再杠杆 beta × ERP - 预期实际增长)
```

价差为正还不构成安全边际，问题在于它是否覆盖盈利基数本身尚未覆盖的风险溢价。成熟企业增长项为零；
成长企业必须给出增长假设，否则不计算缺口，T2 只保留水平值。盈利一侧在分母等级为 `Watch` 或更差时，
使用 [`equity-research/references/earnings-normalization.md`](../equity-research/references/earnings-normalization.md)
给出的正常化口径，而不是原始 TTM。

把这个口径画成第二条线：`--normalized-input` 接受一个与 `--input` 日期相同、倍数基于正常化
盈利的 CSV，用弱化色画出，并在摘要 JSON 的 `normalized.gap_vs_reported` 和
`normalized.percentile_gap` 里报告差距。两条序列必须来自同一个价格序列；日期不同，工具会拒绝。

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/chain-nvda-band.csv \
  --output nvda-pe-band.svg \
  --real-yield-input real10y.csv \
  --spread-table-output spread.csv \
  --summary-json summary.json
```

收益率 CSV 格式为 `date,real_yield`，单位为百分比，可以为负。每个 PE 日期取七个自然日之内
最近的一个收益率；超过这个间隔该日期记为缺失。摘要 JSON 里的 `spread` 对象带 `status`：

- `Full`：窗口内匹配日期不少于 `--min-obs`，报告水平值、P20/P80 和百分位。
- `Partial`：匹配日期不足，只报告水平值，估值读数只能表述为「相对自身历史」。

聚合规则见方法文件：四项全满才是完整读数；三项时确信度封顶 `medium`；两项时估值不能作为行动
立场的理由；一项或零项为 `not solvable`。在盈利质量闸门通过、且分母等级至少为 `Watch` 之前，
任何检验结果都不能称为便宜或昂贵；分母为 `Unverified` 时同时撤销这两个词，估值层证据记为
`gap`，并禁止任何以估值为依据的行动立场。

## 8. 在 skill 里怎么用

可以直接问 equity-research skill：

```text
Use $equity-research 给我看英伟达的 PE(TTM) 估值带，43.6x 在它自己的历史里处在什么位置。
Use $equity-research 把微软当前倍数放进一个五年滚动百分位带里。
```

skill 会进入 `valuation-band` 模式，输出：

- 倍数和分母口径。
- 采样频率、窗口、观测数、是否覆盖完整周期。
- 序列是按当日已知口径，还是按期间对齐口径。
- 带的算法和覆盖率（P20/P80、P16/P84、log-PE μ ± kσ，或原始均值 ± kσ）。
- 当前位置、百分位、斜率。
- 价格变动中的 EPS(TTM) 贡献和倍数贡献。
- 失败检查，以及哪些检查不可用。
- 估值读数和确信度封顶。

如果问的是「估值高不高」，skill 会进入 `valuation-read`，报告四项检验并逐项标注状态，而不是
只凭估值带作答。

如果继续问“那该怎么做”，skill 会进入 `decision-framework`；估值带本身不产生行动立场。
如果宿主无法渲染图表，skill 应输出紧凑表格回退，而不是描述一张没有生成的图。

## 9. Figure Contract

`Valuation Band` 图必须包含：

- 标题：`[Company] PE(TTM) Band`；篮子用 `[Basket] PE(TTM) Band`。
- 副标题：代码、窗口、观测数、最后更新日期、reported 或 adjusted 口径。
- x 轴：日期；y 轴：PE(TTM)。最后一个点就是当前值。
- 一条线：point-in-time PE 序列。
- 三条线或阴影带：每个日期只用当时滚动窗口算出的下轨、中轨、上轨。Folio `line-chart` 最多
  三个序列；当 PE 线和上下轨已经占满三个序列时，把中轨放进表格和图注，而不是丢掉一条边界。
- 读数：当前 PE、当前百分位、斜率方向、当前下轨、中轨、上轨，放在指标条和带读数表里。
- 页脚：来源、TTM 公式、带算法、覆盖率，以及 `descriptive, not a signal`。

规则：

- 日期 `t` 的带只能使用 `t` 及之前的观测。
- 不要在最后一个点上标数值。图表达的是趋势和相对带的位置；数值放在指标条、表格和图注里。
- 线与带使用同一分母口径。
- 不要为了显得极端而截断 y 轴；从零开始，或在图注中说明截断。
- 宿主无法画图时，输出同字段的表格回退。
- 不能把图说成买入/卖出信号、目标价或均值回归概率。

脚本为独立 SVG 实现了这些元素，并且只在最新点上画一个点、不标数值。NVIDIA 案例用 Folio 画同样的
元素：图只覆盖最新的 750 个观测窗口（2023-10-02 至 2026-08-27），这样每个画出的日期都带带值。
builder 写出的 fixture 在时间轴上放 12 个等间隔日期：PE(TTM) 线，以及每个日期各自的下轨（P20）
和上轨（P80）。最后一个点是当前倍数，不标数值。图注承担合约里副标题和页脚要求的内容——代码、
reported 口径的 TTM 及其公式、窗口、最后更新日期、带算法、覆盖范围，以及 `descriptive, not a
signal`——图下的表格承担读数和窗口诊断：当前 PE、百分位、斜率、下轨、中轨、上轨，有效样本量、
钉住区间和带宽度。`embed-drawing` 会生成可见的 12 行数据表、宿主适配记录和最终字号检查；
`scripts/pe_band_chart.py` 仍是独立图表的回退方案，并输出逐日的
`date,pe,lower,middle,upper,percentile` 表。

## 10. NVIDIA 示例

仓库跟踪的案例是 `examples/lens-v019-chain-nvda.html`（中文版 `examples/lens-v019-chain-nvda.zh-CN.html`），对应序列是
`examples/data/chain-nvda-band.csv`。序列的盈利一侧是已披露数据：TTM 净利润和封面股本来自每个日期
当时已公开的 EDGAR company facts，经 `scripts/lens_data.py pit` 生成。价格一侧不是：它是带种子的
几何随机游走（种子 19，拆股后口径起点 22.00，漂移 0.68，波动率 0.35，按 Cboe 交易日历共 1,255
个交易日）。因此这条带是示例性的，案例给它标了 `Exclude` 处理：它用来演练方法，不支持任何结论、
任何水平判断，也不支持均值回归概率。

带使用 750 个观测的滚动窗口和 P20/P80：

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/chain-nvda-band.csv \
  --output nvda-pe-band.svg \
  --window 750 --min-obs 250 \
  --method percentile --lower 20 --upper 80 \
  --title "NVIDIA PE(TTM) Band" \
  --subtitle "NVDA · 1,255 observations · rolling 750-observation window · reported-basis TTM · through 2026-08-27" \
  --source "Source: EDGAR company facts for TTM net income and shares; seeded price path, not a price record" \
  --note "Point-in-time rolling band. Descriptive, not a signal, forecast, or target price."
```

结果：当前 PE 43.55x，下轨 36.01x，中轨 45.17x，上轨 59.63x，百分位 44.27，斜率 rising。
倍数落在自身带内，略低于滚动中轨。

在案例里这不算 T1。T1 为 `Missing`：唯一带日期的价格序列是示例性的，没有来自任何记录的未复权
收盘价（Tier 2 或厂商）可以构建 point-in-time PE 带；而且即使价格是真实的，示例里被钉住的下轨和处在自身历史第 2.98
百分位的带宽度也支撑不了读数。T2 为 `Missing`（2026-08-27 的 10 年期实际收益率为 2.34%，但盈利
收益率需要真实价格，且分母为 `Unverified`），T3 为 `Missing`（WACC 无法构造：没有 ERP 族、没有
自下而上的 beta、没有市值权重），T4 为 `Missing`（8 家同业分布在 6 个财年末日期，没有市场中位数，
没有价格就算不出同业倍数）。聚合读数为 `not solvable`，估值层是 gap，「便宜」和「昂贵」都不用。
案例的标签是 `hold`，确信度 `low`，证据 `gap`，或有性 `standing`；约束在盈利质量红旗，不在估值。

同一窗口的分解由 EPS 主导：2023-10-02 至 2026-08-27，价格 +675.0%，EPS(TTM) +1,814.6%，倍数
−59.5%，因此价格上涨不是重估。引用价格和 EPS 两项之前先读第 6 节的提醒：窗口跨过了 2024-08-28
的拆股口径切换，而脚本自己的诊断是按存储值比较两端的。

对同一份序列加 `--diagnostics`：最新窗口有 750 个观测、745 个不同取值，`pinned_segment` 为真——
下轨在 431 个观测里停在 36.01x（2024-12-26 至 2026-08-27），因为整个区间内 P20 位置上是同样的
两个观测（2024-04-12 和 2024-11-18）。无论如何带都是描述性的；诊断说明的是窗口里有多少在动。

案例本身走 Folio 路径。`tools/examples/build_chain_case.py` 从仓库跟踪的序列生成 `line-chart`
fixture，写到 `reports/chain-nvda-band-folio.json`（中文版为 `reports/chain-nvda-band-folio.zh-CN.json`，均已 gitignore）：从 2023-10-02 起取 12 个等间隔
日期的 PE(TTM) 线，以及每个日期各自的下轨（P20）和上轨（P80），画在时间轴上。DSL 上限是 12 个
类别、3 条序列，所以案例抽样取日期而不是画 1,255 个逐日点，中轨放在图注和图下的表格里。填入宿主
槽位：

```bash
python3.12 ~/.claude/skills/folio/scripts/folio.py embed-drawing \
  reports/chain-nvda-band-folio.json \
  --host-contract a4-portrait \
  --host-file path/to/host-with-chain-band-slot.html \
  --output-host path/to/filled.html \
  --artifact-dir examples/assets/folio \
  --slot chain-band \
  --caption "<由 builder 从状态卡生成>" \
  --profile embed
```

命令会写出图、可见的无障碍数据表和宿主适配记录，`verify-drawing-host` 负责校验。builder 会跑完
整个流程；重建案例或把 fixture 换到别的宿主时，再走这条命令。

## 11. 表格回退

无法渲染图表时，使用 `--table-output` 的 CSV，或下面这张紧凑表：

| 日期 | PE | 下轨 | 中轨 | 上轨 | 百分位 |
|---|---:|---:|---:|---:|---:|
| 2026-08-27 | 43.55 | 36.01 | 45.17 | 59.63 | 44.27 |

再加一句文字摘要：`PE 43.6x，P20/P80 带 36.0x–59.6x，中轨 45.2x，百分位 44.3，斜率 rising，
750 观测窗口，共 1,255 个观测。` 不要描述没有生成的图。

Folio `embed-drawing` 路径会根据 fixture 的序列自动生成可见表格，因此图和回退表不会在绘图值上
不一致。脚本的 `--table-output` CSV 则给出每个日期的中轨和百分位；宿主需要完整逐日序列而不是
图中 12 个日期样本时，用它。

## 12. 发布前检查

- [ ] 整个窗口的 TTM 利润为正且可比。
- [ ] 窗口内至少 750 个观测；优先 1,250 个或一个完整周期。
- [ ] 最新窗口内至少有 250 个有效观测。
- [ ] 已说明采集密度：盈利每季度一个值并带披露日期；市值每个交易日一个值，或按周并说明窗口后果。
- [ ] 序列已标注为按当日已知口径，或按期间对齐且仅作描述。
- [ ] TTM 分母对回 filings，或把确信度封顶在 `medium`。
- [ ] 已说明价格记录：Tier 2 来源，或通过双源一致性检查的厂商收盘价，标 `vendor-derived` 并把确信度封顶在 `medium`。
- [ ] 明确 reported 与 adjusted 口径，且不混用。
- [ ] 使用总市值和全部股份类别；处理股本变化。
- [ ] 篮子：已说明成分规则、两个加总使用同一批成分、不做加权。
- [ ] 滚动、point-in-time；不用全样本带做信号。
- [ ] 已检查知悉日期：没有任何一行使用晚于价格日期才披露的盈利。
- [ ] 已读诊断：有效样本量和钉住区间与位置一起报告。
- [ ] 分母等级为 `Watch` 或更差时，已画出正常化盈利的线。
- [ ] 写清窗口、观测数、算法和覆盖率。
- [ ] 报告位置、百分位、斜率、环境，以及 EPS/PE 分解。
- [ ] 跑失败检查；缺失项标为 unavailable。
- [ ] 生成图或表格回退；不虚构图表。
- [ ] Folio 折线图不超过 12 个类别、3 条序列；中轨在表格和图注里；最后一个点不标数值；y 轴截断已说明。
- [ ] 图注写明 `descriptive, not a signal`。
