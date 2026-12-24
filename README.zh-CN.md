<p><img src="assets/lens-mark.svg" width="44" height="44" alt="lens 标记"></p>

# lens

[English](README.md)

lens 把公开财报和市场价格，变成 AI agent 能为之辩护的研究标签：价格隐含了什么、盈利是否真实、证据允许说什么。

六个 skill 共用一层参考规则——市场环境、行业、公司、催化、组合与交易计划。每个结论最后只有一个标签、约束它的那条条件，以及必须复核的日期。

仓库地址：https://github.com/taoquo/lens-skills

站点：https://lens.taoquo.com

## 目录

- [Skills](#skills)
- [安装](#安装)
- [使用示例](#使用示例)
- [共享契约](#共享契约)
- [数据纪律](#数据纪律)
- [跨层覆盖](#跨层覆盖)
- [决策链](#决策链)
- [示例](#示例)
- [站点](#站点)
- [校验](#校验)
- [免责声明](#免责声明)

## Skills

| Skill | 用途 |
|---|---|
| `equity-research` | 覆盖美股、港股、A股的个股研究，包含质量评分、盈利质量筛子、基本面、隐含预期估值、四检验估值判读、历史估值带、护城河、区域披露规则、风险信号和数据时效性。 |
| `market-regime-monitor` | 市场环境判断，覆盖流动性、情绪、仓位、估值拥挤度、确信度评分、风险预算影响和跨市场风险传导。 |
| `sector-industry-research` | 行业与产业链研究，覆盖周期位置、供需、库存、价格、产能、利润池、政策/技术变化、交易表达、同业比较和上市公司映射。 |
| `catalyst-event-monitor` | 事件驱动研究，覆盖未来催化、预期差、市场定价、交易设定、情景路径、事件前观察数据和事件后 thesis 更新。 |
| `portfolio-risk-monitor` | 组合与观察池风险体检，覆盖集中度、轻量量化风险快照、风险暴露、优先级排序、回撤情景和再平衡观察信号。 |
| `trade-plan-risk-manager` | 将市场、行业、个股、催化剂和组合研究转成非个性化的条件交易计划，覆盖设定质量、风险触发、执行检查和交易后复盘。 |

## 安装

从开源仓库安装：

```bash
npx skills add https://github.com/taoquo/lens-skills --all
```

或者克隆仓库后，把 skill 软链接/复制到 Codex 项目。每个 skill 通过 `../references/...` 读取共享规范，因此顶层 `references/` 目录必须和各 skill 目录放在同一层：

```bash
git clone https://github.com/taoquo/lens-skills.git
cd lens-skills

mkdir -p your-project/.codex/skills

# 方式 A：本地开发时使用软链接
for skill in */SKILL.md; do
  ln -s "$PWD/${skill%/SKILL.md}" "your-project/.codex/skills/${skill%/SKILL.md}"
done
ln -s "$PWD/references" your-project/.codex/skills/references

# 方式 B：复制到独立项目
for skill in */SKILL.md; do
  cp -R "${skill%/SKILL.md}" your-project/.codex/skills/
done
cp -R references your-project/.codex/skills/
```

从克隆仓库构建可分发 `.skill` 包：

```bash
bash scripts/build-skills.sh
ls dist/*.skill
```

## 使用示例

```text
Use $equity-research 分析英伟达最新年度财报和估值。
Use $equity-research 分析腾讯控股的长期质量和关键风险。
Use $market-regime-monitor 现在美股市场是不是太拥挤。
Use $market-regime-monitor 当前流动性对港股/A股影响如何。
Use $sector-industry-research 分析某个行业周期和关键上市公司受益方向。
Use $sector-industry-research 比较中国和全球出口制造产业链的利润池变化。
Use $catalyst-event-monitor 梳理某家公司未来 12 周可能改变 thesis 的事件。
Use $catalyst-event-monitor 复盘一次产品发布是否强化或削弱了原 thesis。
Use $portfolio-risk-monitor 检查观察池的集中度、共同风险因子和优先级。
Use $portfolio-risk-monitor 判断哪些持仓应进入加仓候选、减仓复核或退出复核观察桶。
Use $trade-plan-risk-manager 把一个个股 thesis 转成包含入场、失效、风险单位和复核触发的条件交易计划。
Use $trade-plan-risk-manager 复盘一笔交易属于 thesis 错误、时机错误、风险框架错误还是执行错误。
```

## 共享契约

`references/skill-contract.md` 存放所有 skill 继承的操作规则：只做公开市场研究、不做个性化建议、强制共享路由（`skill-contract.md` 加四份共享引用）、证据分级纪律、结论门禁行为、三个时间戳与五个时效等级，以及六个必需输出块及其顺序。它还规定了开头 `## Conclusion` 块的总结规则——面向不熟悉这套方法的读者写三到六句，不出现规则、测试或屏幕 ID——并要求封闭词表的术语在首次出现时用读者的语言解释。审稿闸门把作者、审稿人、修订人和发布/终校分开，对 stance 不是 `hold` 的标签执行红队检查，并要求 `What Would Change The View` 使用可测量触发器。

它还定义了跨 skill 运行的研究状态卡：同一张卡携带问题、日期、模式、各层读数、标签、约束条件、时效性、来源池 ID 和待解问题。各份 `SKILL.md` 只保留自己领域特有的 Core Rule、证据来源、门禁、降级矩阵、工作流和输出模板。

`VERSION` 是唯一版本源。`scripts/validate-skills.sh` 会校验每份 `SKILL.md`、`VERSION` 与 `CHANGELOG.md` 最新标题一致，并校验中英文 README 的示例覆盖和图片路径与 `examples/` 匹配；同时校验 `scripts/feeds.json` 与 `references/market-data-feeds.md` 中的 registry 表一致。

## 数据纪律

`references/data-discipline.md` 存放所有 skill 共用的数据规则，各份 `SKILL.md` 只补充自己领域特有的部分：

- 优先使用官方源和一手来源，全仓统一的三级证据模型；
- 来源池使用稳定 ID，并建立 claim 到来源的映射；同一份公告被多家供应商转载不算多个独立来源；
- 事实、估计、观点在句子层面分开标注，来源紧贴对应的 claim；
- `as_of`、`published_at`、`retrieved_at` 分开记录，不得合并成一个日期；
- 封闭枚举的时效等级：`Fresh`、`Lagged`、`Stale`、`Undated`、`Unavailable`；
- 核心数字校验表：原文措词、单位、期间、交叉核对，以及四种处理方式之一；
- 静默失败检查：成功状态但错误 payload、空列表歧义、单位缩放、标识符漂移、字段漂移、占位行和过期接口；
- 跳市场对比前必须标注单位、币种、会计准则和财年口径；
- 用户输入分为计划参数、事实声明、偏好三类，使用前先跑一致性检查；
- 缺失数据标记为 unavailable 并当作确信度与证据的上限，不得硬转成看多或看空信号。

每个 skill 还各自带一张降级矩阵，把“缺失或过期的输入”映射到“必须采取的处理方式”，让数据缺口以确定方式改变输出，而不是写一句备注就过。

`references/market-data-feeds.md` 是运行可以访问的公开数据源 registry，`scripts/feeds.json` 是它的机器可读副本。registry 列出 25 个数据源，覆盖美股、港股、A股和全球宏观，每一行记录 tier、鉴权方式、限频、许可、陷阱、最近一次 health 检查成功的日期和状态；只有在 `python3 scripts/lens_data.py health` 成功并记录日期之后，一行才是 `verified`。可用性矩阵在运行开始前就说明每种方法在各市场能拿到什么——港股和 A 股没有实际利率曲线，因此 T2 走名义替代——以及拿不到时的回退读数。`scripts/lens_data.py` 把一个数据源抓成快照并写出 envelope，用 `--offline` 重放快照且不打开任何连接，并从 companyfacts 快照与未复权价格序列重建时点 PE 序列，并按价格序列确认的拆股重述股本与 EPS。`scripts/price_feed_check.py` 比对两份厂商快照的日期与收盘价，只有在没有任何检查失败时才写出价格文件；用这种价格构建的带是 Tier 3，标注 provenance `vendor-derived`，确信度封顶 `medium`。`scripts/lens_calc.py` 把估值算术做成带已知答案测试的纯函数，方法文件逐步指明所调用的函数。三个工具都只用标准库，任何测试都不会访问外部主机。

skill 在不同会话之间没有记忆，所以 `references/calibration.md` 定义了默认开启的 `research-log/`：每次产出研究标签的运行，在给出输出之前先把状态卡写入 `research-log/runs/<run_id>.json`，1 周 / 1 个月 / 3 个月的复核节奏才能真正闭环。状态卡是唯一事实来源，不再维护按公司分的叙述文件；需要人读时用 `scripts/lens_log.py render <run_id>` 生成 Markdown 视图。该目录已 gitignore，首次创建时在输出里用一句话说明；用户可以只跳过某一次运行；存在 `research-log/disabled` 文件则整个日志关闭。日志只存标的代码、日期、问题、模式、层读数、标签、边界、触发器、来源池、核心数字，以及组合层的聚合暴露（前三大权重、簇数量、最大簇），不存权重明细、成本基础、账户信息或个人数据。`scripts/lens_log.py` 用 `init`、`write`、`validate`、`append`、`close`、`due`、`report`、`render` 维护它：派生的校准行写入 `research-log/calibration.jsonl`，季度报告给出按 stance 的命中率、conviction 单调性、证据缺口闭合率、contingency 结果、错误归因、衰减动作和规则变更提案。

同一份文件还定义了 `Thesis Decay`（论点衰减）：未重新确认的标签不默认仍然成立；价格向论点方向运动但基本面证据没有跟上时，应该降低而不是提高确信度。`references/review-and-calibration.md` 保留发布前审稿闸门：七个内容维度、`PASS` 或 `REVISE`、八条阻塞条件、作者/审稿人/修订人/发布人的职责分离、满足红队触发条件时的红队检查，以及输出定稿前的有限轮修订。

## 跨层覆盖

十份跨层 reference 不归任何单一 skill，因为它们会影响决策链上不止一层。各自的加载触发条件列在 `references/skill-routing.md`：

- `references/implied-expectations.md`：把估值问题从“值多少钱”反转为“当前价格隐含了什么假设”。先拆分 EV 中的零增长部分与增长部分，再用反向 DCF 只求解一个变量并将其翻译成绝对量（终局年收入、销量、隐含市占率），并将常见倍数读作一条可检验的命题。DCF 不适用的业务模型（银行、保险、REIT、公用事业、周期品、未盈利平台、未有收入生物科技）另有对应的求解对象。安全边际不再表达为对测算公平价值的折价，而是隐含假设与历史记录的距离。
- `references/cost-of-capital.md`：贴现率是搭出来的，不是选出来的。无风险利率、股权风险溢价的口径、自下而上并在目标资本结构上再加杠杆的 beta、国别风险、债务成本、租赁与少数股东权益、市值权重，共同给出低/中/高三点 WACC，每个分量都标明来源与日期。文件同时给出商业模式替换（银行与保险用股权成本、REIT 用资本化率、公用事业用准许回报、未盈利公司不用 beta 推 WACC）、拒绝不合理贴现率的合理性检查，以及让 T2 的要求利差与 WACC 使用同一口径 ERP 的规则。
- `references/earnings-quality-screens.md`：把定性的红旗清单转成可计算的比率和阈值。现金转化、应计比率、营运资金与收入增速差、成本资本化、资产负债表完整性，全部只需一份财报加上年同期数据即可算出，不依赖数据供应商。阈值突破数量直接映射到确信度上限与 stance 上限；行业替换表说明哪些筛子不适用、换成什么。
- `references/credit-and-cross-asset.md`：股权是次级索偿权。市场层面的信用利差、实际利率、通胀预期、期限溢价、美元互换基差进入市场环境判断；到期债阶梯、契约安全垫、评级轨迹进入个股分析。地产、金融、重资产、未盈利成长行业，缺信用读数不是“精度略低”，而是直接封顶标签。
- `references/base-rates.md`：任何概率、可能性用词、情景权重或历史比较之前，必须先给出参照类和历史基础概率。八列表格要求未调整的基础概率与调整后估值并列；少于大约 20 个案例的比率只能作个案参考；需要这张表却没有的 claim 不带数字，并把 conviction 封顶在 `medium`。
- `references/short-and-relative-value.md`：把空头视角和相对价值配对升为一等研究对象，已确认的红旗不再只能用来扣确信度。使用空头语言前必须有已核实的借券、自由流通、拥挤度数据；拿不到就只能停在 `avoid only`。
- `references/capital-allocation-record.md`：衡量管理层把现金花到哪里去了。先做五年来源与使用账本，两侧必须配平，才允许对记录下判断；再用 12 条回报筛子衡量每条路径挣回了多少，包括含商誉与剔除商誉双口径、三年与五年双窗口的 ROIIC，累计减值对累计并购对价，大额并购前后三年 ROIC 变化，回购均价在公司自身股价区间的分位数，回购金额对 SBC，以及净稀释。另有 7 条筛子衡量说过的话兑现了几次，从指引兑现率到薪酬 KPI 里究竟有没有资本效率指标。聚合读数决定估值允许给出多少再投资信用：`disciplined` 按历史 ROIIC 计，`adequate` 封顶在 WACC，`value-leaking` 低于 WACC，`destructive` 直接切换到零增长锚。

- `references/market-data-feeds.md`：把数据源当作“供应商的记录”，而不是市场本身。文件把来源分为有文档的公开 API、官方记录、官方市场数据、无文档的供应商端点、聚合渲染五类；它本身就是运行可以访问的端点 registry，`scripts/feeds.json` 是其机器可读副本；用可用性矩阵在运行开始前说明每种方法在各市场能拿到什么；并记录容易被当成真数据的陷阱。时点规则要求使用未复权收盘价与该日已知的盈利，并把固定窗口的单一分位数当作描述性读数，而不是自身历史检验。
- `references/consensus-record.md`：给一致预期标日期。远期倍数、隐含增长率、预期修正或实际对预期的比较，都要记录 `consensus_date`、贡献者数量、30/90 天修正方向和离散度；没有日期的快照是 `Undated`，不能支撑倍数结论。
- `references/label-migration.md`：把 v0.15 之前的输出、日志条目或示例映射到多维标签。旧标签只在这份文件、`CHANGELOG.md` 与 `docs/verification.md` 里出现。

`references/skill-routing.md` 同时给出 `Out Of Scope` 表：加密资产、外汇直盘、商品期货、债券选券、期权策略、可转债定价、未上市公司、基金筛选、组合优化与仓位计算、税务与法律建议、ESG 评分、盘中执行、个人财务规划均不在覆盖范围内。每一行都指明了范围内最接近的替代读数，而不是让模型自行发明框架。

## 决策链

每个 skill 负责研究流程中的一层。归属划分见 `references/skill-routing.md`。`references/scoring-standard.md` 存放共享评分规则、各层领域读数到共用标签的映射，以及具有约束力的决策链限制。多个 skill 同时适用时，按完整决策链处理：

```text
市场环境 -> 行业/产业设置 -> 公司质量与估值 -> 催化剂/时机 -> 组合角色与风险 -> 研究标签 -> 条件交易计划与风险复核
```

### 研究台模式

`references/skill-routing.md` 为跨 skill 请求定义四种模式：

| 模式 | 适用场景 | 层序 |
|---|---|---|
| `quick` | 单一层就能回答 | 只走拥有该问题的 skill |
| `full` | 需要沿决策链给出研究标签 | 市场环境 -> 行业 -> 公司 -> 估值 -> 催化剂 -> 组合 -> 标签 |
| `event` | 决策点是某个有日期的事件 | 市场环境（背景级） -> 公司 -> 估值 -> 催化剂，需要时再接交易计划 |
| `portfolio` | 问题是暴露、集中度或优先级 | 组合 -> 市场环境 -> 公司 |

每种模式都给出跳过规则和缺层封顶；一次运行仍然只输出一个标签、一个约束条件和一个复核日期。这些模式是路由辅助，不是新 skill，也不是运行时。

各版本改动记录见 [CHANGELOG.md](CHANGELOG.md)。

## 示例

`examples/` 目录有 1 个使用 Folio 排版的案例，分中英文两个版本：v0.19 的 NVIDIA 全链条运行，基准日 2026-08-27。中文版翻译数字周围的措辞，封闭枚举保持英文，并读取同一张状态卡和同一条带序列。这个案例替换了 7 个早于 v0.15 的案例。

连续长图默认折叠。PDF 适合按 A4 分页阅读，HTML 是排版源文件。

### 案例索引

覆盖关系是至少一个 skill 对一个案例：6 个 skill、1 个案例的两个版本、12 行。

| Skill | 案例 | 页数 | 文件 |
|---|---|---:|---|
| `equity-research` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `equity-research` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `market-regime-monitor` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `market-regime-monitor` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `sector-industry-research` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `sector-industry-research` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `catalyst-event-monitor` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `catalyst-event-monitor` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `portfolio-risk-monitor` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `portfolio-risk-monitor` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |
| `trade-plan-risk-manager` | `lens-v019-chain-nvda` | 24 | [HTML](examples/lens-v019-chain-nvda.html) · [PDF](examples/lens-v019-chain-nvda.pdf) · [PNG](examples/lens-v019-chain-nvda.png) |
| `trade-plan-risk-manager` | `lens-v019-chain-nvda.zh-CN` | 26 | [HTML](examples/lens-v019-chain-nvda.zh-CN.html) · [PDF](examples/lens-v019-chain-nvda.zh-CN.pdf) · [PNG](examples/lens-v019-chain-nvda.zh-CN.png) |

### 案例预览

<details>
<summary><strong>全链条 · NVIDIA 全链条研究案例</strong> — 24 页</summary>

以 2026-08-27 为基准日重建的一次 full 模式运行：市场环境、行业、公司与估值、催化剂、组合、交易计划，最后给出研究标签 `hold` / 置信度 `low` / 证据 `gap` / 条件 `standing`，约束来自盈利质量红旗。估值带跑在示意价格路径上，不支撑任何结论。每个数字都可追溯到 `examples/data/chain-nvda-state.json` 中的研究状态卡。

![全链条案例](examples/lens-v019-chain-nvda.png)

</details>

<details>
<summary><strong>全链条 · NVIDIA 全链条研究案例（中文版）</strong> — 26 页</summary>

同一次运行的简体中文版。章节、表格和图表的序列标签都已翻译；标签取值、时效等级、检验状态、规则 ID 和来源 ID 保持英文，每个数字都是状态卡里的那个数字。

![全链条案例（中文版）](examples/lens-v019-chain-nvda.zh-CN.png)

</details>

### 输出与覆盖

案例把六个强制输出块作为收尾一章的六个小节：`Red Flags`、`Decision Impact`、`What Would Change The View`、`Data Freshness`、`Evidence Sources` 和 `Disclaimer`。三张审计表在正文里只列决定性的 12 行，并点名输出旁边的附件文件，由它承载全部行：`examples/lens-v019-chain-nvda.audit.md` 和 `examples/lens-v019-chain-nvda.zh-CN.audit.md`；开头的总结先于第一张表给出结论、最强的理由和复核日期，每个封闭词表术语首次出现时都附带解释。`Data Freshness` 表记录 `references/data-discipline.md` 定义的三个时间戳，并用五个封闭枚举值 `Fresh` / `Lagged` / `Stale` / `Undated` / `Unavailable` 给每一项输入定级，因此确信度上限能追溯到具体某一项缺失或滞后的输入。核心数字核对表列出决定性数字的发布方、定位链接、交叉核对和处理方式。带评分的层额外包含 `Score Summary` 表；`trade-plan-risk-manager` 按 `references/scoring-standard.md` 的例外规则改用 `Setup Quality`。中文版把同样六个块印成 风险信号 / 决策影响 / 什么会改变观点 / 数据时效性 / 证据来源 / 免责声明，免责声明为 本报告为公开市场研究，仅供参考，不构成投资建议。 `scripts/validate_output.py --lang zh-CN` 按这套措辞读取；不带该参数时它会去找英文块并失败。案例只用于展示输出预览，不构成投资建议。

v0.9 重建了英文案例；v0.10 增加了历史估值带方法和第 7 个案例；v0.11 增加研究质量层；v0.12 增加对抗式审稿、可证伪触发器、静默失败检查和行为验证记录；v0.13 增加四检验估值判读，并围绕它重建估值案例；v0.14 增加盈利正常化与资本成本的构造步骤、标签阶梯、同业组协议、一致预期记录、校准日志和数据源到字段的操作手册；v0.15 用四维研究标签替换了标签阶梯，并增加研究状态卡、输出校验器和研究日志；v0.16 增加数据源 registry、抓取工具、时点拼接、估值计算器、T2 名义替代和基础概率表要求；v0.17 用全链条案例替换了此前的 7 个案例，新案例由研究状态卡生成，并把案例的数字与发布标签纳入 CI，还在案例的状态卡上演示了校准闭环；v0.18 关闭了 v0.17 全量复跑留下的修正项，并重命名了案例。v0.19 把估值带整理成七阶段制作流程，按它重建了案例，并增加了案例的中文版。

### 重新生成案例

案例是产物，不是手写稿。`tools/examples/` 是生成器，`examples/` 是导出的 HTML 以及渲染出的 PDF 与 PNG。生成器运行一次会写出两个版本：英文版，以及经由 `tools/examples/chain_case_zh.py` 中的翻译记忆生成的中文版。生成器读取 `examples/data/chain-nvda-state.json` 与 `examples/data/chain-nvda-band.csv`，文档里的数字没有状态卡之外的来源。文档里印出的数字不在状态卡或带序列里，或者封面的发布标签不是 `VERSION` 时，一致性检查会失败，因此版本号提升之后要重建案例。重建 HTML 需要 `~/.claude/skills/folio` 下的模板与 CLI，以及 [tools/examples/README.md](tools/examples/README.md) 列出的渲染工具链。

```bash
python3 tools/examples/build_chain_case.py
bash scripts/render-examples.sh examples/lens-*.html
```

### 估值带教程

方法、数据格式、命令行工具和读图方式见[历史估值带教程](docs/valuation-band.zh-CN.md)。带的方法本身在 `equity-research/references/valuation-band.md`，把它当作 T1 来用的四检验判读在 `equity-research/references/valuation-read.md`。序列可以用 `python3 scripts/lens_data.py pit` 从 companyfacts 快照与未复权价格序列重建；图表通过 `--diagnostics` 接收窗口诊断（有效样本量、钉住区间、带宽度分位数）。案例本身是 Folio `line-chart`，画的是倍数相对自身滚动带的位置；本地绘图脚本仍是无依赖的独立回退：

```bash
python3 scripts/pe_band_chart.py \
  --input examples/data/chain-nvda-band.csv \
  --output pe-band.svg \
  --table-output pe-band.csv \
  --summary-json summary.json
```

## 站点

`site/` 存放发布在 https://lens.taoquo.com 的产品站点：一个静态页，英文与简体中文两个版本，使用 taoque 家族的网页语言，没有 JavaScript，也没有构建步骤。页面写明一句话定位、按链排列的六个 skill、研究标签的四个维度、案例和安装命令。[site/README.md](site/README.md) 记录它的角色、组件、状态和资源。

```bash
python3 -m http.server 4175 --directory site/public   # 本地预览
(cd site && npm run deploy)                           # 发布（Worker lens-site）
```

## 校验

```bash
# 校验目录结构、frontmatter、reference 路由、共享契约、输出块顺序、
# 版本一致性和示例覆盖
bash scripts/validate-skills.sh

# 措辞不变量：标签、枚举、路径、计数、模式矩阵、中英文 README 对齐
bash scripts/check-consistency.sh

# 脚本测试套件
bash scripts/test.sh

# 重新打包，并要求 dist/*.skill 与工作区逐字节一致
bash scripts/build-skills.sh
REQUIRE_DIST=1 bash scripts/validate-skills.sh

# 用研究状态卡校验一份已完成的输出
python3 scripts/validate_output.py research-log/runs/<run_id>.json output.md

# CI 对案例做的检查：输出对照它的状态卡，状态卡作为研究日志记录
python3 scripts/validate_output.py --companion examples/lens-v019-chain-nvda.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.html
python3 scripts/validate_output.py --lang zh-CN --companion examples/lens-v019-chain-nvda.zh-CN.audit.md examples/data/chain-nvda-state.json examples/lens-v019-chain-nvda.zh-CN.html
python3 scripts/lens_log.py validate examples/data/chain-nvda-state.json

# 列出数据源 registry、检查已启用的数据源、抓取一个数据源、重放快照
python3 scripts/lens_data.py feeds
python3 scripts/lens_data.py health
python3 scripts/lens_data.py fetch <feed_id> --param <key>=<value> --as-of <YYYY-MM-DD>
python3 scripts/lens_data.py --offline fetch <feed_id> --param <key>=<value> --as-of <YYYY-MM-DD>

# 比对两份厂商 K 线快照；只有在没有任何检查失败时才写出价格文件
python3 scripts/price_feed_check.py --primary <snapshot>.json --secondary <snapshot>.json --symbol <ticker> --start <YYYY-MM-DD> --end <YYYY-MM-DD> --output close.csv

# 估值算术；利率用小数
python3 scripts/lens_calc.py spread --beta 1.2 --erp 0.05 --g 0.02
python3 scripts/lens_calc.py band --input examples/data/chain-nvda-band.csv
```

脚本按目录结构自动发现 skill，新增 skill 无需改脚本或 CI。GitHub Actions 在每次 push 和 pull request 上执行同样的命令。结构校验不测试行为；[docs/verification.md](docs/verification.md) 记录标签封顶、来源池、红队审稿、可证伪触发器、静默失败检查和数据层的行为场景，并明确哪些尚未运行。

## 免责声明

本仓库 Skill 仅用于研究和教育参考，不提供个性化投资、法律、税务或财务建议。公开市场投资存在风险，可能损失本金。
