# FAC-21｜索引｜设施排障 Runbook 总表与公开设施事故案例库

> **一句话**：这一篇把前 20 篇正文末尾的 20 份清单、241 项检查，按四个维度和五个使用时机重新编目，列出每份清单第一条能在终端执行的命令；再把各篇第 5 章里的 47 起公开案例按失效模式归档，标出每起案例是哪一道防线没守住，以及它们共有的五种放大器。
>
> 🎯 **这篇文档解决什么问题**：设施清单在值班时常被用错时机。全书 254 项检查里，为告警与事故中准备的只有 44 项，其余要在选址评审、投运验收、检修窗口前或年度审计时才派得上用场。公开案例里冗余设备大多在场：14 起站内供电事故中，9 起坏在控制回路和配电末端。失冷到第一批设备关机，五起事故从 47 分钟到 212 分钟不等，时间够人工处置，前提是有人知道先做什么。潜伏缺陷常在检修、到点或重启那一刻才暴露，GCE 2016 年那个被静默禁用的电源模块潜伏了 35 天。
>
> 使用方式：第 1 章用脚本盘点清单，给出按维度和按时机的两张索引表；第 2 章是每份清单第一条命令的速查；第 3–5 章是公开案例库，每起案例一节并链回原篇；第 6 章归纳五种放大器，给出把公开案例改成演练题的步骤。值班时可直接翻到第 2 章开头的告警入口和第 7 章的使用清单。文中公开资料核对于 2026 年 12 月。

## 导读 · 先给结论

- **全书 22 份清单、266 项**：正文 FAC-01–20 共 20 份清单、241 项，供电、制冷、灾害与故障域、硬件机群四个阶段各 48 项，AI 设施阶段 49 项；加上 [FAC-22](./22-facility-arithmetic.md) 的 13 项和本篇第 7 章的 12 项，共 22 份、266 项。数字由第 1.1 节的脚本在仓库根目录实数得到。
- **告警中能直接用的只有 44 项**：按主要执行时机给正文与 FAC-22 的 254 项归类，复盘与年度审计 83 项，选址与设计评审 64 项，告警与事故中 44 项，投运与验收 34 项，检修窗口前 29 项。值班时的入口是第 2 章的告警分流和各清单的首条命令。
- **供电事故多坏在控制与末端**：14 起站内供电事故里，4 起坏在控制回路或 PLC，5 起坏在断路器、熔断器、整定值和电源模块这一类配电末端。Google Cloud europe-west2-b 2026 年的主备 PLC 共用同一组上游欠压传感器，都判断市电还在，没有启动柴发[[4]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)；Azure West Europe 2023 年两台 PDU 断路器停在测试遗留的 160 A，设计值是 380 A[[12]](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)。
- **失冷到第一批设备关机以几十分钟计**：Azure South Central US 2018 年雷击电压骤升停掉机械制冷，47 分钟后存储服务器开始热关机[[32]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)；Google Cloud europe-west2-a 2022 年热浪中多套冗余冷却同时失效，212 分钟后主动关停服务器[[21]](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2)。
- **潜伏缺陷到点才暴露**：HPE 2019 年的公告预计，固件早于 HPD8 的部分 SAS SSD 通电满 32,768 小时即失效，同时投入使用的盘很可能几乎同时失效[[39]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)；GCE us-central1-f 2016 年一次 UPS 测试让路由设备一侧的电源模块被静默禁用，35 天后另一路检修时设备关机[[13]](https://status.cloud.google.com/incident/compute/16017)。

本篇不新增机制，只把四个维度上的清单和事故重新排列。电力连续性的事故集中在第 3 章，热余量在第 4 章前半，物理故障域分散在第 3 章的检修窗口案例和第 4 章后半，硬件可靠性在第 5 章。第 6 章的五种放大器横跨四个维度：各维度的冗余，往往在同一类地方被打破。

![全书 22 份清单 266 项，前四个阶段各 48 项](assets/21-facility-runbook-index/fig-01.svg)

| 章节 | 回答的线上问题 | 核心机制 | 首选工具 |
|---|---|---|---|
| 第 1 章 | 全书有多少清单，什么时候用哪一份 | 按维度与时机重排 254 项 | 盘点脚本、`calc/21.py` |
| 第 2 章 | 告警响了先敲哪条命令 | 每份清单的第一条可执行命令 | ipmitool、Redfish、BACnet、smartctl |
| 第 3 章 | 供电冗余在哪一环失守 | 控制回路、配电末端、保护动作与电网共振 | FAC-01–04、FAC-12、FAC-17、FAC-19、FAC-20 清单 |
| 第 4 章 | 失冷、火灾、水浸与外部灾害怎样穿过冗余 | 热缓冲、整楼停电、共享路径 | FAC-05–11 清单 |
| 第 5 章 | 批次、固件与维修闭环怎样让冗余同时失去 | 潜伏缺陷、闭环卡点 | FAC-13–16、FAC-18 清单 |
| 第 6 章 | 这些事故共有哪些放大器，怎样改成演练题 | 五种放大器 | 演练五步 |
| 第 7 章 | 值班、检修窗口和年度评审怎样用这些清单 | 按时机调用 | 12 项检查 |

## 第 1 章 · 清单盘点：22 份清单、266 项，按维度和时机索引

全书清单的项数很整齐：FAC-01–19 各 12 项，FAC-20 与 FAC-22 各 13 项。难的是调取：同一份清单里，有的项在选址时做，有的项在告警响了以后做，按篇号翻找会在值班时浪费几分钟。

### 1.1 用脚本数清单

清单项的写法全书统一为行首 `- [ ] `，门禁脚本 `tools/check_book.py` 也按这个格式计数。在仓库根目录运行下面的命令，按 H1 标题里的阶段名汇总：

```bash
for f in book/[0-9][0-9]-*.md; do
  printf '%s\t%s\t%s\n' "${f#book/}" "$(head -1 "$f" | awk -F'｜' '{print $2}')" "$(grep -c '^- \[ \] ' "$f")"
done | awk -F'\t' '{print; if (!($2 in n)) o[++m]=$2; n[$2]+=$3; if ($3>0) {k[$2]++; c++}; t+=$3}
  END {for (i=1;i<=m;i++) printf "%s: %d lists, %d items\n", o[i], k[o[i]], n[o[i]]; printf "total: %d lists, %d items\n", c, t}'
```

```text
01-power-chain.md	供电	12
02-ups-generator.md	供电	12
03-rack-power-budget.md	供电	12
04-tier-availability-math.md	供电	12
05-air-cooling-airflow.md	制冷	12
06-chillers-heatwave.md	制冷	12
07-liquid-cooling.md	制冷	12
08-thermal-ride-through.md	制冷	12
09-fire-suppression.md	灾害与故障域	12
10-natural-hazards-siting.md	灾害与故障域	12
11-physical-fault-domains.md	灾害与故障域	12
12-facility-ops-human-error.md	灾害与故障域	12
13-hardware-failure-rates.md	硬件机群	12
14-burn-in-acceptance.md	硬件机群	12
15-repair-rma-spares.md	硬件机群	12
16-firmware-bmc-fleet.md	硬件机群	12
17-gpu-rack-power-density.md	AI 设施	12
18-gpu-fleet-hardware-failures.md	AI 设施	12
19-power-capacity-supply-chain.md	AI 设施	12
20-efficiency-sustainability.md	AI 设施	13
21-facility-runbook-index.md	索引	12
22-facility-arithmetic.md	索引	13
供电: 4 lists, 48 items
制冷: 4 lists, 48 items
灾害与故障域: 4 lists, 48 items
硬件机群: 4 lists, 48 items
AI 设施: 4 lists, 49 items
索引: 2 lists, 25 items
total: 22 lists, 266 items
```

正文 20 份清单共 241 项（4 × 48 + 49），平均每份 12.05 项；去掉本篇的 12 项，第 1.2、1.3 节索引的范围是正文加 FAC-22 共 254 项。

### 1.2 按四个维度索引

前 16 篇按全书四个维度各 4 篇，清单也就各 48 项。AI 设施阶段的四份清单跨维度：FAC-17 兼顾母排配电、风液混合散热与机架荷载，FAC-18 覆盖 GPU 机群可靠度与分域备机，FAC-19 的 12 项里 11 项是电力容量与接入，FAC-20 一半是 UPS 模式与电压扰动、一半是能效与提温。下表把这四份清单的项序拆到各维度下（同一项可落在两个维度）：

| 维度 | 主清单 | 项数 | AI 设施篇里相关的项 | 先回答的问题 | 事故在 |
|---|---|---|---|---|---|
| 电力连续性 | [FAC-01](./01-power-chain.md)–[FAC-04](./04-tier-availability-math.md) | 48 | FAC-17 第 2–7、10–12 项，FAC-19 第 1–11 项，FAC-20 第 7–13 项（27 项） | 失去一路以后，幸存路的负载率还在 100% 以下吗 | 第 3 章 |
| 热余量 | [FAC-05](./05-air-cooling-airflow.md)–[FAC-08](./08-thermal-ride-through.md) | 48 | FAC-17 第 2、8、9 项，FAC-18 第 5、9 项，FAC-20 第 1、2、4–6 项（10 项） | 失冷以后几分钟到 32 ℃，降载是自动还是人工 | 第 4 章前半 |
| 物理故障域 | [FAC-09](./09-fire-suppression.md)–[FAC-12](./12-facility-ops-human-error.md) | 48 | FAC-17 第 1 项，FAC-18 第 10、12 项，FAC-19 第 6、12 项（5 项） | 两个故障域共享哪一栋楼、哪座变电站、哪条光缆 | 第 4 章后半、第 3 章检修案例 |
| 硬件可靠性 | [FAC-13](./13-hardware-failure-rates.md)–[FAC-16](./16-firmware-bmc-fleet.md) | 48 | FAC-18 全部 12 项，FAC-20 第 5 项（13 项） | 同一冗余组里是否同批次、同固件、同通电小时 | 第 5 章 |

![四个维度各有 48 项主清单，AI 设施篇多落在电力](assets/21-facility-runbook-index/fig-02.svg)

AI 设施篇偏向电力（27 项）与硬件机群（13 项），是因为百千瓦机柜、电网接入与能效变更首先改写了配电和并网边界，而万卡串联作业把板卡、光模块与分域备机变成了高频约束。热余量那 10 项覆盖高密排残余风冷、冷板流量底线与提温变更：FAC-20 第 4 项要求在提温变更前用 FAC-08 的斜率重算到 32 ℃ 的分钟数，少于 3 分钟时把降载改为自动执行。

### 1.3 按五个使用时机索引

每一项只归入它主要执行的那个时机：季度巡检归入复盘与年度审计，雷暴、热浪一类预警期归入告警与事故中，检修收尾核验归入检修窗口前。归类是本篇的判断，逐项结果写在 `calc/21.py` 的 `TIMING` 表里，脚本会核对每份清单的项数与归类数一致：

```text
== 3. Items by timing
  A 选址与设计评审: 64 items in 16 lists
  B 投运与验收: 34 items in 13 lists
  C 检修窗口前: 29 items in 11 lists
  D 告警与事故中: 44 items in 15 lists
  E 复盘与年度审计: 83 items in 19 lists
  classified: 254 items (FAC-01..20 and FAC-22)
```

| 时机 | 项数 | 集中在哪几份清单 | 典型动作 |
|---|---|---|---|
| 选址与设计评审 | 64 | FAC-22 全部 13 项；FAC-19 第 1–6、8、11、12 项；FAC-04 第 1–5、7 项；FAC-11 第 1–3、5、8、9 项；FAC-18 第 10、12 项 | 核对 Tier 认证阶段、洪水位差值、上级变电站与分域备机，用 `tools/arith.py` 复算冗余与提前量 |
| 投运与验收 | 34 | FAC-14 全部 12 项；FAC-07 第 1–4 项；FAC-17 第 1、2、4 项；FAC-18 第 4、5、7 项；FAC-08 第 5、6 项 | 到货核对固件与通电小时、24 h 烤机与线速压测、机柜荷载与液冷保压冲洗 |
| 检修窗口前 | 29 | FAC-12 第 1–10 项；FAC-16 第 5–8、12 项；FAC-01 第 2、4、12 项；FAC-04 第 10、11 项；FAC-17 第 3 项 | 在役路整定值与合并负载、同源 UPS 机柜排空、清零告警、PSU 冗余、固件浸泡期 |
| 告警与事故中 | 44 | FAC-06 第 6–12 项；FAC-08 第 7–12 项；FAC-15 第 2–7 项；FAC-17 第 6、7、10、12 项；FAC-18 第 2、3、11 项 | 冷机故障码分流、T1–T5 分级降载、电源架降级封顶、转柴发斜率闭锁、Xid 与行重映射摘除 |
| 复盘与年度审计 | 83 | FAC-02 第 1–4、6、7、10–12 项；FAC-13 第 1–5、8、12 项；FAC-09 第 1–3、5、6、11、12 项；FAC-15 第 1、8–12 项；FAC-18 第 1、6、8、9 项 | 电池容量测试、AFR 与千节点天故障率、探测覆盖、备件水位、柠檬节点与批次热场建档 |

![254 项检查按时机分，告警中直接可用的只有 44 项](assets/21-facility-runbook-index/fig-03.svg)

这张分布说明两件事。一是选址与设计评审 64 项、投运与验收 34 项，合计 98 项，占 254 项的 38.6%，多数设施故障的防线在上线之前就已定型。二是告警与事故中的 44 项里有 26 项在 FAC-06、FAC-08、FAC-15、FAC-17、FAC-18 五篇，传统供电四篇合计只有 4 项：供电告警一响，能做的多是确认与通知，真正起作用的防线在检修窗口前那 29 项和年度审计里。

## 第 2 章 · 每份清单先敲哪条命令

每份清单的第一条可执行命令，是值班头几分钟里最便宜的一步：它多半是只读的，几秒内给出一个能排除一类假设的读数。本章的取法是按清单顺序找第一项带终端命令或可读数据点的检查，原文引用 `calc/NN.py` 的算术项跳过（这些算式已收进 FAC-22 的 `tools/arith.py`），没有命令的清单写出第一项具体动作。命令原样摘自各篇 Runbook，只把续行合成一行。

告警响了以后的入口与每份清单的第一项不完全相同，按告警来源分三支。供电类：[FAC-02](./02-ups-generator.md) 第 9 项（`upsSecondsOnBattery` 超过接力预算而柴发未合闸，按最高级别通知现场）、[FAC-01](./01-power-chain.md) 第 4 项、[FAC-03](./03-rack-power-budget.md) 第 12 项（支路跳闸先查对侧）。热类：[FAC-08](./08-thermal-ride-through.md) 第 7 项（进风中位数 ≥ 28 ℃ 持续 15 s）、[FAC-06](./06-chillers-heatwave.md) 第 9 项（读故障码）、[FAC-07](./07-liquid-cooling.md) 第 11 项（漏液先电后水）。硬件类：[FAC-13](./13-hardware-failure-rates.md) 第 6 项、[FAC-15](./15-repair-rma-spares.md) 第 4 项（隔离前容量预检）、[FAC-16](./16-firmware-bmc-fleet.md) 第 9 项（KEV 命中后 24 小时内给出受影响机器数）。

![告警按来源分三支，各有一份清单的入口项](assets/21-facility-runbook-index/fig-04.svg)

### 2.1 供电（FAC-01–04）

| 篇目 | 项 | 第一条可执行命令 | 判据与动作 |
|---|---|---|---|
| [FAC-01](./01-power-chain.md) | 第 4 项 | `ipmitool sdr type "Power Supply"` | 任一 PSU 的 `Status.Health` 不为 `OK`，或 `LineInputStatus` 为 `LossOfInput`、`OutOfRange`，该服务器已是单电源，单路维护前修复或迁走业务 |
| [FAC-02](./02-ups-generator.md) | 第 1 项 | 读 `UPS-MIB::upsOutputSource.0` | 值为 `bypass(4)` 时负载直连市电，断电转换约 10 ms；需要 0 ms 转换的负载，确认 UPS 处于在线双变换或 PFC 旁路模式 |
| [FAC-03](./03-rack-power-budget.md) | 第 3 项 | 读 `/redfish/v1/PowerEquipment/RackPDUs/{id}/Branches/{id}` 的 `BreakerState` | 任何 `Tripped` 立即告警，不等待功率阈值；不可管理的 PDU 记为盲区，单路检修前人工核对每个支路 |
| [FAC-04](./04-tier-availability-math.md) | 第 1 项 | 无终端命令：在 Uptime 或 TIA-942 公示名录核对证书 | 仅持设计认证（TCDD）或自称 Tier 3.5 的机房按未验证拓扑对待，要求带假负载的现场拉闸报告 |

FAC-01 第 2 项原文引用 `calc/01.py` 的 `load_after_loss`，对应 FAC-22 的 `python3 tools/arith.py afterloss <ρ> <k>`，输出超过 100% 时不放行单路检修。

### 2.2 制冷（FAC-05–08）

| 篇目 | 项 | 第一条可执行命令 | 判据与动作 |
|---|---|---|---|
| [FAC-05](./05-air-cooling-airflow.md) | 第 3 项 | 定时拉取 Redfish `ThermalMetrics` 的 `Intake` 温度 | $`\text{RCI}_{\text{HI}}`$ 低于 96% 列入整改，越过允许上限的当日现场排查 |
| [FAC-06](./06-chillers-heatwave.md) | 第 1 项 | `facility:cooling_load_kw:sum / ((count(bacnet_chiller_available == 1) - 1) * facility:chiller_derated_cap_kw:min)` | 按近 5 年屋顶最高实测进风折算后比值 `> 0.95`，入夏前清洗风冷翅片、校验高温套件，或冻结该可用区新算力上架 |
| [FAC-07](./07-liquid-cooling.md) | 第 7 项 | `curl -sk -u "$BMC_USER:$BMC_PASS" https://<cdu-bmc>/redfish/v1/ThermalEquipment/CDUs/1/Filters/1` | 端差较设计值恶化超 +2 ℃，或主滤芯压差上升致 `Flow / ΔP` 下滑超 15%，在线切换备用滤芯 |
| [FAC-08](./08-thermal-ride-through.md) | 第 3 项 | `ipmitool -I lanplus -H "$BMC_IP" -U "$BMC_USER" -P "$BMC_PASS" sdr type Temperature` | 保留出厂 42 ℃ / 47 ℃ 告警线即为盲区；BMC `UpperCaution` 可下调至 33–35 ℃，编排层按 28 / 31 / 34 / 37 / 40 ℃ 分级接管 |

FAC-06 的冷机故障码分流在第 9 项：`bacrp <id> 3 6 85`（电网电压暂降）、`bacrp <id> 3 92 85`（冷凝高压）、`bacrp <id> 3 94 85`（高温进水闭锁）。三类处置方向不同，读错一位，就会在屋顶反复复位一台起不来的冷机。

### 2.3 灾害与故障域（FAC-09–12）

| 篇目 | 项 | 第一条可执行命令 | 判据与动作 |
|---|---|---|---|
| [FAC-09](./09-fire-suppression.md) | 第 1 项 | 无终端命令：从最远采样孔吹烟测试 | 吸气式探测传输时间超过 60 秒则调整管网或分区 |
| [FAC-10](./10-natural-hazards-siting.md) | 第 7 项 | `upsc <ups>@<host>` | 看 `ups.status`（OL 为市电、OB 为电池）、`battery.charge` 和 `battery.runtime`；一次放电后电池未必充满，再失电的风险写进值班交接 |
| [FAC-11](./11-physical-fault-domains.md) | 第 1 项 | `aws ec2 describe-availability-zones --query "AvailabilityZones[].{Name:ZoneName,ID:ZoneId}"` | 容灾文档里只有逻辑名、没有 AZ ID 或 physicalZone 的条目逐条补齐；主备落在同一物理可用区的当周迁移（第 2 项） |
| [FAC-12](./12-facility-ops-human-error.md) | 第 1 项 | 无终端命令：从保护装置读出在役路每台断路器的实际整定值，与 SCP 整定表逐台比对 | 合并负载超过实际整定值的 80% 则不开窗 |

### 2.4 硬件机群（FAC-13–16）

| 篇目 | 项 | 第一条可执行命令 | 判据与动作 |
|---|---|---|---|
| [FAC-13](./13-hardware-failure-rates.md) | 第 6 项 | `smartctl -A /dev/sdX` | 读 5、187、188、197、198 与 9 号属性；前五项任一从 0 变为非 0 列入观察 |
| [FAC-14](./14-burn-in-acceptance.md) | 第 1 项 | `smartctl -i`、`smartctl -A`、`nvme smart-log` | 落在厂商公告范围内的数量大于 0 时上线前统一升级；按（阈值 − 当前通电小时）÷ 24 算剩余天数，不足 90 天的优先 |
| [FAC-15](./15-repair-rma-spares.md) | 第 2 项 | `stressapptest -s 10800 -M <可用内存 MB>` | 按误报关闭的机器回池前加压 3 小时；同一信号 30 天内复发超过 10% 时，把加压复现设为该类告警的必经步骤 |
| [FAC-16](./16-firmware-bmc-fleet.md) | 第 1 项 | Redfish `FirmwareInventory`（`rf_firmware_inventory.py` 或等价脚本） | BMC 不可达或缺少 `FirmwareInventory` 的机器单列；覆盖率低于 99% 时先修清单，再谈升级 |

### 2.5 AI 设施与索引卷（FAC-17–20、FAC-22）

| 篇目 | 项 | 第一条可执行命令 | 判据与动作 |
|---|---|---|---|
| [FAC-17](./17-gpu-rack-power-density.md) | 第 5 项 | `cmsh -c "device; powershelfoverview"` | ORv3 51 V 母排跌破 46 V（54 V 跌破 52 V）或同架 PSU 电流偏差 `> 15%` 时立即告警并重插更换 |
| [FAC-18](./18-gpu-fleet-hardware-failures.md) | 第 3 项 | `nvidia-smi -q -d ROW_REMAPPER` | `Pending == 1` 自动重置生效，`Failure == 1` 或单 Bank 8 行配额耗尽立即下线走 RMA |
| [FAC-19](./19-power-capacity-supply-chain.md) | 第 1 项 | 原文引用 `calc/19.py`，对应 `python3 tools/arith.py trigger <g> <L>`（FAC-22 第 13 项） | 当前利用率超过 $`u^*`$ 而下一期还没立项的园区，列入容量风险清单并上报 |
| [FAC-20](./20-efficiency-sustainability.md) | 第 6 项 | `ipmitool -I lanplus -H $BMC -U $USER -P $PASS sdr type Temperature \| grep -i inlet` | 超过推荐区间上限 27 ℃ 的服务器占比大于 1% 时，暂停继续提温 |
| [FAC-22](./22-facility-arithmetic.md) | 第 1 项 | `python3 tools/arith.py nplus <N> <r>` | 结果再乘 0.9 红线；实测单模块负载高于结果时补模块或迁出负载 |

20 份正文清单里，FAC-04、FAC-09、FAC-12 三份的清单项没有终端命令，第一项都是核对文件或现场测试；FAC-19 只引用了复算脚本。前三份对应认证、消防和检修规程，读数在纸面与现场，值班系统里拉不到。

## 第 3 章 · 公开事故库（一）：供电链与切换失败

本章收 19 起：14 起在机房围墙以内，5 起来自电网侧。站内 14 起里冗余设备几乎都在场，失守的是让冗余接上来的那一环：控制回路或 PLC 4 起（3.2、3.4、3.5、3.14），断路器、熔断器、整定值、电源模块这类配电末端 5 起（3.7、3.8、3.9、3.12、3.13），保护动作范围超出预期 2 起（3.3、3.10），柴发或电池没接住 2 起（3.1、3.6），电弧越过配电与制冷的隔离 1 起（3.11）。其中 4 起发生在单路检修或单路运行期间（3.4、3.8、3.12、3.13）。每节只写原篇核对过的事实，标签照抄原篇。

![14 起站内供电事故，9 起坏在控制回路和配电末端](assets/21-facility-runbook-index/fig-05.svg)

### 3.1 【公开事故】AWS us-east-1，2012-06-29：两次失电，发电机都没接上

雷暴中 19:24 第一次失电时，一个机房的发电机全部启动，但每台投入时都没能输出稳定电压；相隔 33 分钟的 19:57 第二次失电后仍未切到发电机，20:04 服务器开始掉电，20:24 全部机柜恢复供电，约 7% 的 us-east-1 EC2 实例受影响[[1]](https://aws.amazon.com/message/67457/)。失效的防线：柴发投入与切换判据，复盘没有给出根因。详见 [FAC-01](./01-power-chain.md) 第 5.1 节。

### 3.2 【公开事故】AWS EU West，2011-08-07：一台 PLC 没把发电机并上

供电商一台 110 kV 变压器故障后，一台 PLC 没有完成一部分发电机的并网，AWS 当时判断是它检测到大的接地故障；UPS 很快放完，该可用区几乎所有 EC2 实例和 58% 的 EBS 卷失电，从 10:41 到人工同步后部分发电机上线用了 73 分钟[[2]](https://aws.amazon.com/message/2329B7/)。失效的防线：并机所依赖的那一台 PLC。详见 [FAC-01](./01-power-chain.md) 第 5.2 节。

### 3.3 【公开事故】Cloudflare PDX-04，2023-11-02：接地故障保护停掉全部柴发

一路市电因计划外检修停电，运营商启动柴发补缺口，没有通知 Cloudflare；约 11:40（UTC）一台变压器接地故障，保护动作把全部发电机一起停掉，两路市电与 10 台发电机全部离线，电池按说撑约 10 分钟，约 4 分钟后开始失效[[3]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)。11:40 以后的设施内部经过，复盘注明是未获运营商确认的推测；恢复时损坏的断路器多于现场备件。失效的防线：保护动作的范围，以及使用方对非常规运行方式不知情。详见 [FAC-01](./01-power-chain.md) 第 5.3 节。

### 3.4 【公开事故】Google Cloud europe-west2-b，2026-10-20：PLC 认为市电还在

设施因 B 路检修处于单路（1N）状态时，A 路因外部电缆故障失电；PLC 的欠压传感接在进线断路器上游、不查断路器位置，主备 PLC 同一逻辑、共用传感器，都没有发出柴发启动命令，UPS 约 5 分钟的后备耗尽，主要影响在 6 小时 8 分钟内解除[[4]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)。失效的防线：柴发启动判据，主备 PLC 是同一个共因。详见 [FAC-02](./02-ups-generator.md) 第 5.1 节。

### 3.5 【公开事故】Azure West US，2026-02-07：柴发启动了，负载没转过去

现场变压器故障使数据中心失去市电，柴发按设计启动，控制系统的级联故障阻止了负载自动转换；07:54 故障，07:58 用户受影响，215 分钟后才全部改由柴发供电[[5]](https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G)。失效的防线：转换控制，控制系统的不一致状态还放慢了送电。详见 [FAC-02](./02-ups-generator.md) 第 5.2 节。

### 3.6 【公开事故】Azure South Central US，2024-12-26：转柴发途中电池故障

埋地高压线路接地短路，三个数据大厅中两个转柴发成功，第三个在转换途中出现 UPS 电池故障，负载掉电；先做安全评估，从失电到供电完全恢复 136 分钟[[6]](https://azure.status.microsoft/en-us/status/history/?trackingId=CNF4-N_0)。失效的防线：只需撑几十秒的那一段电池，故障形态复盘没有披露。详见 [FAC-02](./02-ups-generator.md) 第 5.3 节。

### 3.7 【公开事故】Monnit，2026-10-05：备用路上同一位置的断路器也跳了

机柜 PDU 过载跳开一个断路器，负载转到备用路后，同一位置的断路器也跳了，网络设备失电，报告把原因写为负载不均[[7]](https://status.monnit.com/issues/6ac4148c2318dc6837e94928)。从连接中断到服务在备用数据中心恢复 68 分钟。失效的防线：常态负载超过单侧回路能接住的份额，告警只在断开之后。详见 [FAC-03](./03-rack-power-budget.md) 第 5.1 节。

### 3.8 【公开事故】Wikimedia eqsin，2018-10-14：A 路断路器静默跳开，两天后 B 路检修

A 路计划检修后，一个 A 路机柜内断路器仍跳开着，站点在告警未清时放回 DNS；B 路按计划失电，站点全黑 2 h 10 min，设施技术员复位断路器后恢复[[8]](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)。从 A 路失电到 B 路失电共 47 h 59 min。失效的防线：PDU 不可管理，支路状态不可见，放回流量前没有清零告警。详见 [FAC-03](./03-rack-power-budget.md) 第 5.2 节。

### 3.9 【公开事故】Wikimedia eqiad，2019-01-15：PDU 一侧失去一相

A3 机柜 B 侧 PDU 失去至少一相，报告标题写的是熔断器熔断；9 台主机掉线，其中两台数据库代理影响多个内部服务[[9]](https://wikitech.wikimedia.org/wiki/Incidents/20190115-PDU-fuses-blown)。主机为何在一侧失相时掉线，报告没有说明。失效的防线：PDU 功率指标没进监控，代理集中在一个机柜。详见 [FAC-03](./03-rack-power-budget.md) 第 5.3 节。

### 3.10 【公开事故】AWS Sydney，2016-06-04：长电压暂降让 DRUPS 倒灌耗尽

区域变电站故障走出一段异常漫长的电压暂降，隔离 DRUPS 与市电的断路器没能及时跳开，飞轮储能倒灌进电网耗尽，两条供电列同时掉电[[10]](https://aws.amazon.com/message/4372T8/)。复算市电失去到供电恢复 81 分钟，到近乎全部实例恢复 575 分钟。失效的防线：隔离断路器在长暂降下迟跳，两条供电列用的是同一种 DRUPS 设计。详见 [FAC-04](./04-tier-availability-math.md) 第 5.1 节。

### 3.11 【公开事故】Google Cloud europe-west3-c，2024-10-23：一台 PDU 电弧同时伤到制冷

PDU 电弧闪络造成部分失电，同时波及制冷，机房升温；141 分钟后主动下电，202 分钟后人工恢复供电，459 分钟（7 小时 39 分钟）事件结束[[11]](https://status.cloud.google.com/incidents/e3yQSE1ysCGjCVEn2q1h)。失效的防线：配电与制冷之间的物理隔离。详见 [FAC-04](./04-tier-availability-math.md) 第 5.2 节。

### 3.12 【公开事故】Azure West Europe，2023-01-18：单路检修撞上 160 A 遗留整定值

计划维护停掉一路，另一路两台 PDU 断路器过载跳闸，整定值 160 A 是热负载测试遗留，应设 380 A[[12]](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)。首个存储单元 16 分钟恢复，另一个因 ToR 的 BGP 要手工恢复拖到 206 分钟。失效的防线：开窗前没有核对在役路的实际整定值。详见 [FAC-12](./12-facility-ops-human-error.md) 第 5.1 节。

### 3.13 【公开事故】Google Compute Engine us-central1-f，2016-08-22：35 天前的测试留下静默隐患

一次 UPS 维护让路由设备静默禁用了一侧电源模块，监控未通知，维护前后的巡检都没发现；35 天后另一次维护停掉第二路，设备关机，可用区与区外网络中断 25 分钟[[13]](https://status.cloud.google.com/incident/compute/16017)。失效的防线：窗前巡检读不到电源模块的管理状态。详见 [FAC-12](./12-facility-ops-human-error.md) 第 5.2 节。

### 3.14 【公开事故】Cologix MIN1，2026-08-06：一条遗留 EPO 回路接到两套 UPS

楼宇电气作业碰到业主控制的共享电气间里的面板，接通一条接到两套 UPS 的遗留远程 EPO 回路，两套 UPS 同时离线；55 分钟后供电恢复，22 小时 46 分钟后拆除这条线[[14]](https://lists.micemn.net/hyperkitty/list/mice-discuss@lists.micemn.net/message/UHV7GX3J47EQJEHYDBRR44ZMBITSQMDU/attachment/12/2026.08.10MINFacilityUPSIssue.pdf)。来源是经客户转发到公开邮件列表的运营方客户通报。失效的防线：两套 UPS 共享一条位于第三方区域的控制输入。详见 [FAC-12](./12-facility-ops-human-error.md) 第 5.3 节。

### 3.15 【公开事故】NERC 东部互联，2024-07-10：约 1,500 MW 数据中心负荷同时转备用

230 kV 线路永久故障，自动重合闸让 82 秒内出现 6 次故障，约 1,500 MW 数据中心负荷被用户侧保护转到备用电源，约 1,260 MW 几个小时没有回网；报告判断主因是重合闸与扰动计数保护（典型 1 分钟内 3 次）相互作用，未点名运营方[[15]](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。失效的防线：多站相同整定的共因动作，以及转备用后要人工并网。详见 [FAC-20](./20-efficiency-sustainability.md) 第 5.1 节、[FAC-19](./19-power-capacity-supply-chain.md) 第 5.1 节。

### 3.16 【公开事故】ERCOT 加密矿场，2023-01 至 2025-09：26 次大负载穿越事件

每次都有一个或多个加密矿场间接失负荷超过 100 MW；矿场没有 UPS，恒功率电源在电压跌落时几乎立即停机[[16]](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)。报告还指出变频冷却设备 0.96 标幺值的欠压整定过于敏感，这一点对数据中心同样适用。详见 [FAC-19](./19-power-capacity-supply-chain.md) 第 5.2 节。

### 3.17 【公开事件·审计报告】Dominion 劳登县，2022 与 2024：通电日期由电网决定

2022 年 Dominion 因输电约束暂停劳登县新增数据中心负载 3 个月，2024 年 7 月通知客户新增大负载预计多花 12–36 个月[[17]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。审计报告没有失效经过和受影响兆瓦数；同一电力公司区域的多个园区共享这组约束。详见 [FAC-19](./19-power-capacity-supply-chain.md) 第 5.3 节。

### 3.18 【公开事故】Dominion 片区电网数据中心，2025 年论文披露：14.7 Hz 极限环振荡

邻近一条输电线停运、附近 4 台共 267 MW 水电机组降出力离线后，片区出现约 14.7 Hz（在 14.6–14.8 Hz 间漂移）的无阻尼电压与无功振荡，持续近 2 小时，调度员把电网侧 STATCOM 设为吸收 71 MVAR、压低母线电压后才平息；数据中心业主确认振荡来自站内 UPS 输入级：10–11 Hz 模态失稳、撞上控制器限幅后形成 14.7 Hz 极限环[[51]](https://doi.org/10.1016/j.segan.2025.101735)[[52]](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)。失效的防线：UPS 输入级控制在弱电网下的稳定裕度，电网侧又看不到围墙内的控制参数。另一座 AI 训练数据中心约 10 MW、0.4 Hz 的强迫振荡是单独一宗事件，见 FAC-17 同节。详见 [FAC-17](./17-gpu-rack-power-density.md) 第 5.1 节。

### 3.19 【公开事故】ERCOT 330 MW 计算负载，2024-10：23 Hz 次同步振荡与限负荷至 300 MW

一座后来爬坡到 330 MW 的大型电力电子计算负载，2024-10-25 因场外通信故障在 24 s 内掉负荷约 300 MW，掉负荷前没有故障；10-28 负荷再超 300 MW 时，高速录波器（20 点/周波）录到约 23 Hz、峰峰值约 50 MW 的次同步振荡。ERCOT 令该站负荷降到 300 MW 及以下，23 Hz 振荡随之消失，三次谐波畸变仍明显；根因是部分设备运行旧固件，更新前一直限负荷，更新后谐波显著改善但仍未达 IEEE 519[[52]](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)。失效的防线：电力电子设备的固件版本没有纳入并网核验，低速 PMU 又看不清真实振荡模态，要靠 20 点/周波的录波器才确认是 23 Hz。详见 [FAC-17](./17-gpu-rack-power-density.md) 第 5.2 节。

## 第 4 章 · 公开事故库（二）：制冷与热失控，火灾、水浸与外部灾害

失冷事故的时间尺度比供电长一个量级。下图五起事故里，前三起是设备自动热关机，后两起是运维方为防硬件损坏主动下电（europe-west3-c 那起因电弧而起，收在第 3.11 节），从触发事件到第一批设备关机在 47 到 212 分钟之间。这段时间够人工处置，但 4.2、4.5、4.8 三起里，处置卡在了控制器、复位路线和水泵这些不在 IT 监控里的东西上。本章前 8 节是制冷，后 9 节是火灾、水浸、雷击、地震与共享物理路径。

![失冷到第一批设备关机，五起事故在 47–212 分钟](assets/21-facility-runbook-index/fig-06.svg)

### 4.1 【公开事故】Facebook Prineville，2011 年夏（2011-11-17 披露）：新风阀全关成内循环

控制序列的逻辑错误把新风需求置为 0，室外新风阀全关，单程直排风道变成闭式回流，蒸发喷淋 100% 满开，冷通道越过 26.7 ℃、相对湿度越过 95%，多台服务器重启，少量服务器因 PSU 损坏关机[[18]](https://www.opencompute.org/news/learning-lessons-at-the-prineville-data-center/)。复盘推断，PSU 是在加大风量时被吹进了水滴。失效的防线是控制序列没有最小新风下限。详见 [FAC-05](./05-air-cooling-airflow.md) 第 5.1 节。

### 4.2 【公开事故】AWS 东京 ap-northeast-1，2019-08-23：失效安全与人工排风卡在同一批 PLC

环境控制系统主备切换触发第三方代码缺陷，控制主机与 AHU 的 PLC 都无响应，一小部分区域既没有转入最大制冷，也无法手动开启 purge 排风；12:36 起服务器超温掉电，15:21 现场复位 PLC 后复冷，历时 165 分钟，18:30 恢复大部分实例与卷[[19]](https://aws.amazon.com/message/56489/)。失效的防线是失效安全模式与人工旁路都经过同一批 PLC。详见 [FAC-08](./08-thermal-ride-through.md) 第 5.2 节，风路控制见 [FAC-05](./05-air-cooling-airflow.md) 第 5.2 节。

### 4.3 【公开事故】Azure East US 2，2022-06-07：UPS 振荡停掉空调

UPS 模块控制增益偏高，随负载增加产生功率振荡；IT 设备在 UPS 后面没有掉电，AHU 检测到电气畸变后自保停机并等待人工复位，在市电下复位失败，切到柴发后才复位成功；8 个存储扩展单元严重受影响，事件持续 709 分钟[[20]](https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0)。失效的防线是空调末端自保护与供电侧之间的耦合。详见 [FAC-08](./08-thermal-ride-through.md) 第 5.3 节。

### 4.4 【公开事故】伦敦热浪，2022-07-19：Google Cloud europe-west2-a 与 Oracle UK South

希思罗气温达 40.2 ℃。Google 一栋楼的多套冗余冷却系统同时失效，212 分钟后主动关停服务器，内部服务流量一开始被误改为避开全部三个可用区，事件全程 38 h 47 min[[21]](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2)。Oracle UK South 两台冷却机组在被迫超出设计极限运行时失效，部分计算设施保护性关机，约 21 h 50 min 结案[[22]](https://ocistatus.oraclecloud.com/api/v2/incidents/ocid1.oraclecloudincident.oc1.phx.amaaaaaavwew44aa7zoskanlspjh4ll6wxhwxrbkbed4d4cnupxexzqzvlyq.json)。失效的防线是按设计气温选型的冷源，热浪越过设计点后冗余同时归零。详见 [FAC-06](./06-chillers-heatwave.md) 第 5.1 节。

### 4.5 【公开事故】Azure Australia East，2023-08-30：复位路线排错，冷机进水闭锁

雷击引发电压暂降，13 台冷机因群控时序缺陷没有自动重启；现场按相邻顺序逐组人工复位，64 分钟后抵达最后一组 5 台时回水已过热，冷机重启闭锁；109 分钟后设备开始超温关机，关停两个大厅的剩余设备降温后才重启冷机，最后一个 SQL Database 租户环在闪断后 107 h 19 min 疏散完毕[[23]](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)。复盘认为按热负载排序复位，同等人力即可避免客户受损。详见 [FAC-06](./06-chillers-heatwave.md) 第 5.2 节。

### 4.6 【公开事故】OVHcloud 巴黎 P19，2017-06-29：水冷软管开裂打到风冷存储

水冷回路一根柔性塑料软管开裂，冷却液喷入邻侧一个临时混放了五年的风冷存储柜，引发短路停机；语音告警系统当天升级后有缺陷，首名技术员 11 分钟后才到场；阵列抢救失败，转为从备份恢复，约 28 小时 52 分钟后完成[[24]](https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/)。失效的防线是异构设备分房与告警通道。详见 [FAC-07](./07-liquid-cooling.md) 第 5.1 节。

### 4.7 【公开事故】NCAR Cheyenne，2023-06 与 2023-11：服役末期的水冷系统

6 月冷却系统问题损坏两台 InfiniBand 交换机，大规模作业失败率上升，更换要全系统停机[[25]](https://arc.ucar.edu/articles/479)；11 月一台 CDU 故障，两个机柜的计算节点离线待修[[26]](https://arc.ucar.edu/articles/572)。失效的防线是一台 CDU 带两个机柜，冷却退化先表现为网络错误。详见 [FAC-07](./07-liquid-cooling.md) 第 5.2 节。

### 4.8 【公开事故】Google Cloud europe-west4-a，2026-07-15：3 ms 暂降停掉水泵

3 ms 电压暂降中冷机控制器掉线，没有通知冷冻水泵重启，水泵停转使冷机停机，冗余冷源恰因施工不可用；68 分钟后存储集群高温自动关机，大厅升至 44 ℃，281 分钟后制冷完全恢复，客户影响 14 小时 55 分钟[[27]](https://status.cloud.google.com/incidents/3BvH3LVGcupoYqV6F4Nw)。失效的防线是冷机控制器不在 UPS 后面，冗余冷源在施工。详见 [FAC-08](./08-thermal-ride-through.md) 第 5.1 节。

### 4.9 【公开事故】OVHcloud 斯特拉斯堡 SBG2，2021-03-10：下令断电到能射水用了 92 分钟

能源室起火；00:58 下达全站断电指令，OVH 人员先后停掉备用电源，供电方 01:50 远程切断两路 20 kV 进线，BEA-RI 估计到 02:30 现场才电气安全、能大规模射水，此时 SBG2 已全面燃烧并向相邻楼蔓延；园区没有自动灭火，消防供水低于 60 m³/h，火在首警后 9 小时 27 分扑灭[[28]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。失效的防线是同时切断市电、柴发与电池的全站断电路径。详见 [FAC-09](./09-fire-suppression.md) 第 5.1 节。

### 4.10 【公开事故】SK C&C 板桥数据中心与 Kakao，2022-10-15：锂电池室起火

地下三层电池室起火，气体灭火难以压制锂电池；锂电池与部分 UPS 没有完全隔开，UPS 停机，为防喷水漏电又切断了全部电力；按通报时刻复算，扑灭约 8.4 小时，恢复供电约 85.7 小时，Kakao 全部服务恢复约 127.7 小时，同楼做了跨数据中心冗余的 Naver 服务没有中断[[29]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。失效的防线是电池与 UPS 的分隔，以及服务的跨楼冗余。详见 [FAC-09](./09-fire-suppression.md) 第 5.2 节。

### 4.11 【公开事故·媒体报道】ING 布加勒斯特，2016-09-10：放气测试后停了 10 小时

测试 Inergen 气体灭火系统时，喷放对服务器造成意外损坏，13:00 到 23:00 提款机、网银和网站不可用；喷放噪声超过 130 dB 的说法来自媒体，ING 没有确认[[30]](https://www.bbc.com/news/technology-37337868)。失效的防线是放气测试没有按高风险变更准备硬盘负载的迁移。详见 [FAC-09](./09-fire-suppression.md) 第 5.3 节。

### 4.12 【公开事故】Google Compute Engine europe-west1-b，2015-08-13：四次雷击与写缓存

电网四次连续雷击使存储系统短暂失电，一部分最近写入的数据位于更易受长时间或反复电池放电影响的存储上；约 5% 的标准持久盘出现过读写失败，永久丢失的数据不到该区已分配持久盘空间的 0.000001%；状态页窗口 72 小时 10 分，事后分析写明零星 I/O 错误一直持续到 8 月 17 日[[31]](https://status.cloud.google.com/incident/compute/15056)。失效的防线是写缓存对反复放电的保持能力。详见 [FAC-10](./10-natural-hazards-siting.md) 第 5.1 节。

### 4.13 【公开事故】Azure South Central US，2018-09-04：电压骤升停掉制冷

雷击在市电上造成大幅电压骤升，装有浪涌抑制器仍停掉了机械制冷；热缓冲耗尽，47 分钟后存储服务器因温度开始关机，部分硬件在关机前已损坏；异地复制是异步的，团队选择原地恢复，全部缓解距影响开始约 71 小时 11 分[[32]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)。失效的防线是制冷系统对电压骤升的穿越。详见 [FAC-10](./10-natural-hazards-siting.md) 第 5.2 节。

### 4.14 【公开事故】さくらインターネット石狩，2018-09-06：地震全域停电，柴发控制回路故障

地震后北海道全域停电，启停非常用发电机的控制回路故障，发电机没有自动启动，3:54 前后手动启动时部分 UPS 已耗尽，服务中断 3:08–7:44，共 4 小时 36 分[[34]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24775)。现场重油可供连续运行 48 小时，从地震到停下发电设备共 58 小时 57 分，期间市电部分恢复并得到补油协助[[33]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776)。失效的防线是柴发自动启动回路。详见 [FAC-10](./10-natural-hazards-siting.md) 第 5.3 节。

### 4.15 【公开事故】Google Cloud europe-west9，2023-04-25：一栋楼进水起火，多个 zone 停机

漏水从设施内非 Google 区域进入 UPS 室并引发火灾，消防供水用完后，消防指挥官下令这栋楼紧急停电；这栋楼对 Compute Engine 是 europe-west9-a 的集群，对区域 Spanner 是三副本中的两个，对区域 PD 是 79% 卷的一个副本所在地，区域 Spanner 因此失去多数派[[35]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。失效的防线是副本摆放，一栋楼持有多数派。详见 [FAC-11](./11-physical-fault-domains.md) 第 5.1 节。

### 4.16 【公开事故】Google Cloud Interconnect 蒙特利尔，2023-08-14：两个域只剩一条光缆

两个边缘可用域按全冗余设计，但此前的断纤一直未修，两个域实际只剩一条物理路径；第三方电缆井起火烧坏这条租用光缆，zone1 中断 8 小时 55 分，zone2 中断 19 小时 11 分[[36]](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)。失效的防线是备路修复时限。详见 [FAC-11](./11-physical-fault-domains.md) 第 5.2 节。

### 4.17 【公开事故】Cloudflare 核心数据中心，2020-04-15：所有外部连接汇于一面配线架

退役旧设备时，技术员把一面配线架上的线缆也拔掉了，这面配线架承载这个数据中心通往外部的全部连接；控制台与 API 中断 261 分钟，边缘网络照常运行[[37]](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)。运营商分开了、对端分开了，汇合点落在楼内一面配线架上。失效的防线是作业指令没有写明禁止触碰的线缆。详见 [FAC-11](./11-physical-fault-domains.md) 第 5.3 节。

## 第 5 章 · 公开事故库（三）：硬件批次、固件与维修闭环

硬件类事故的共同点是潜伏：缺陷在发作之前不出现在任何故障率统计里，到检修、到点或重启那一刻才同时出现。下图把各篇案例里给出的潜伏时长放在一起，短的两天，长的按通电小时计是三年多到四年多。本章最后一节列出全书 24 个示意场景，它们是按机制构造的算例，单独成节，不与公开案例混排。

![潜伏缺陷在检修、到点或重启那一刻才暴露](assets/21-facility-runbook-index/fig-07.svg)

### 5.1 【公开事故】Backblaze Seagate ST3000DM001，2012–2015：同一型号的年失效率到 47.2%

从 2012 年 1 月起部署的 4,829 块同型号 3TB 盘，到 2015 年 3 月 31 日失效 1,423 块，占 29.5%；按年计，2012 年失效 2.7%，2013 年 5.4%，2014 年 47.2%[[38]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)。原因只有排除项和推测。失效的防线是同型号、同期部署的盘彼此独立这一假设。详见 [FAC-13](./13-hardware-failure-rates.md) 第 5.1 节。

### 5.2 【厂商公告】HPE SAS SSD，2019-11 与 2020-03：通电满 32,768 / 40,000 小时失效

2019 年 11 月的公告写明，固件早于 HPD8 的部分型号通电满 32,768 小时（3 年 270 天 8 小时）失效，盘和数据都不可恢复，同时投入使用的盘很可能几乎同时失效[[39]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)；2020 年 3 月的公告是另一批型号在 HPD7 之前的固件上通电满 40,000 小时（4 年 206 天 16 小时）失效[[40]](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)。这是预防性公告，没有实际失效经过。对应的防线是固件基线与通电小时盘点。详见 [FAC-13](./13-hardware-failure-rates.md) 第 5.2 节。

### 5.3 【公开事故】Meta 查询基础设施，2021 年论文披露：一个核把 Int(1.1^53) 算成 0

Spark 解压流水线里，一个大小有效的文件经幂函数算出的结果为 0，没有写入数据库，数据库随机缺文件；日志和健康监控都看不出异常，排查从多机缩到单机、单线程、单核，最后在第 59 号核上稳定复现 `Int(1.1^53)` 得 0[[41]](https://arxiv.org/abs/2102.11245)。复现程序随后在机群里找出更多有同样问题的机器。失效的防线是只在入场时做的筛查，这类缺陷要贯穿寿命筛。详见 [FAC-14](./14-burn-in-acceptance.md) 第 5.1 节。

### 5.4 【公开事故】Hacker News，2022-07-08：主备 SSD 相隔约 7 小时失效

主服务器约晚上 11 点（太平洋时间）宕机，切到备用服务器，备用服务器约早上 6 点也宕机，两者相隔约 7 小时[[42]](https://news.ycombinator.com/item?id=32030400)，站点停机 7 小时 45 分钟[[43]](https://news.ycombinator.com/item?id=32026571)。两台服务器在不同机柜、不同电路上；托管商按资产记录估算盘的通电时间在 39,984 到 40,032 小时之间，40,000 小时固件缺陷是运营方认同、未经厂商确认的假说[[43]](https://news.ycombinator.com/item?id=32026571)。来源是讨论串里的说明，没有正式复盘。详见 [FAC-14](./14-burn-in-acceptance.md) 第 5.2 节。

### 5.5 【公开事故】Wikimedia Cloud VPS，2019-02-10 至 02-14：RAID 告警 3 天无人处理

一台虚拟化宿主机的 RAID 告警自动生成了工单，3 天无人处理；第二台宿主机也报 RAID 问题后重启失败，64 台虚拟机不可达，团队这时才知道第一台也有问题，排空估算要 3 名工程师干一整天而被推迟[[44]](https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps)。从第一次告警到团队知情是 3 天 3 小时 13 分。失效的防线是工单认领时限，复盘还认为 24 小时厂商更换协议可能不够。详见 [FAC-15](./15-repair-rma-spares.md) 第 5.1 节。

### 5.6 【公开事故】Wikimedia labstore1001，2014-11-06：磁盘柜没有备件

主存储服务器看不到两个磁盘柜，现场逐件替换硬件，最后定位到线缆，宕机 3 小时 04 分；排查中发现磁盘柜在现场没有备件，复盘订购了一台备用磁盘柜[[45]](https://wikitech.wikimedia.org/wiki/Incidents/20141106-Labstore)。失效的防线是按 FRU 种类的备件覆盖。详见 [FAC-15](./15-repair-rma-spares.md) 第 5.2 节。

### 5.7 【公开事故】Wikimedia parsercache pc1008，2020-03-16：检查全绿的性能退化

pc1008 的错误计数全为 0、控制器状态正常，fio 随机读只有同批主机的 58.0%[[46]](https://phabricator.wikimedia.org/T247787)；换上一年前特意多买的备机后指标好转，从 18:00 降级到 19:24 结束共 84 分钟[[47]](https://wikitech.wikimedia.org/wiki/Incidents/2020-03-19_parsercache)。没有日志难以走 RMA，最后重建 RAID、重装系统后恢复。失效的防线是只看计数器的故障判定，补上的是同型号横向性能比较。详见 [FAC-15](./15-repair-rma-spares.md) 第 5.3 节。

### 5.8 【公开事故】GitHub，2016-01-28：同一硬件类别的服务器重启后认不到盘

主数据中心供电短暂扰动，略超过 25% 的服务器重启；重启后起不来的服务器都属于同一个硬件类别，原因是一个已知固件问题让它们看不到自己的盘，几个 Redis 集群的成员分散在不同机柜仍然全部离线；不可用 2 小时 6 分钟[[48]](https://github.blog/news-insights/the-library/january-28th-incident-report/)。失效的防线是固件版本与硬件类别在冗余组里的分布。详见 [FAC-16](./16-firmware-bmc-fleet.md) 第 5.1 节。

### 5.9 【厂商公告】Spectre 变种 2 微码，2018-01：发布、叫停与回退

Red Hat 1 月 16 日发布更新，把微码回退到 2018 年 1 月 3 日之前最后一个已知良好的版本，原因是新微码可能导致系统不稳定[[49]](https://access.redhat.com/errata/RHSA-2018:0093)；1 月 22 日 Intel 建议停止部署这批微码，Microsoft 随后提供只关闭 CVE-2017-5715 缓解的带外更新[[50]](https://support.microsoft.com/help/4078130)。失效的防线是机群级发布前的浸泡，起作用的是事先准备好的回退路径。详见 [FAC-16](./16-firmware-bmc-fleet.md) 第 5.2 节。

### 5.10 【公开事故】橡树岭 Titan 超算，2015–2018：板载电阻硫化银腐蚀更换 58.9% GPU

第二轮返工换入的 K20X 电路板批次因一颗贴片电阻硫化银（$`\mathrm{Ag_2S}`$）腐蚀，使全机系统级 GPU MTBF 从 `2015-Q4` 前高于 33 h 跌至 `2016-Q4` 的 2.7 h（单季故障 813 次），累计滚动更换约 11,000 张卡（占 18,688 张的 58.9%），机柜顶层高温显著加速了老批次失效率[[53]](https://www.osti.gov/biblio/1771896)。详见 [FAC-18](./18-gpu-fleet-hardware-failures.md) 第 5.1 节。

### 5.11 【公开事故】Imbue 4,088 卡 H100 集群，2024 年披露：开荒期停机、PCIe 降宽与缺盲板热回流

511 台 8 卡主机点亮时约 10% 因接线或硬件故障无法启动，能启动的主机约 1/4 因内部线束松脱降宽至 `x4 < x16`，网络柜漏装盲板致大批光模块空载超 70 ℃、首轮压测涌出约 1,800 条误码与闪断告警[[54]](https://imbue.com/research/70b-infrastructure/)。失效的防线是上架盲板核查、PCIe 宽度强校验与满线速烤机验收。详见 [FAC-18](./18-gpu-fleet-hardware-failures.md) 第 5.2 节。

### 5.12 【示意】全书 24 个示意场景

以下 24 节在原篇都标为【示意】，按机制构造，数字为算例，没有具名组织。它们适合直接拿来当演练题的初稿。FAC-07 第 5.3 节（慢渗盲区与 18 MW 功率摆动）原篇已改标【公开事件·审计报告】，材料出自 OCP 白皮书里一个未具名实验室的经验和 Frontier 的设计论文，不是按机制构造的算例，不列入本表，也不计入前面的 47 起公开案例。

| 篇·节 | 场景 | 机制 |
|---|---|---|
| [FAC-01](./01-power-chain.md) 5.4 | A 路计划停电，双电源服务器成批掉电 | PSU 告警被降级、接线错误、休眠 PSU 让两侧之和超额 |
| [FAC-02](./02-ups-generator.md) 5.5 | 雷雨夜两次闪断，第二次柴发没接上 | 电池未充满，柴发处于需人工复位的闭锁 |
| [FAC-03](./03-rack-power-budget.md) 5.4 | B 路检修，A 路一相过载 | 按总功率告警看不出相不平衡 |
| [FAC-04](./04-tier-availability-math.md) 5.3 | 「2N 供电 99.9999%」设计报告的三处漏算 | 共因 β、单路检修暴露、单路径冷源串联 |
| [FAC-05](./05-air-cooling-airflow.md) 5.4 | A2 冷通道混插 H1 节点并漏装盲板 | 回流抬高进风，触发热降频 |
| [FAC-06](./06-chillers-heatwave.md) 5.3 | 市政断水叠加排污阀卡开 | 备水提前见底，冷凝器结垢 |
| [FAC-07](./07-liquid-cooling.md) 5.4 | 快插半锁紧叠加滤芯脏堵 | 单托盘流量跌落，秒级过热降频 |
| [FAC-08](./08-thermal-ride-through.md) 5.4 | 训练与存储混合机房失冷 | 无序热保护对照自动分级卸载 |
| [FAC-09](./09-fire-suppression.md) 5.4 | BBU 机柜热失控遇上气体灭火 | 保持期后可燃气积聚 |
| [FAC-10](./10-natural-hazards-siting.md) 5.4 | 河边园区的地下油泵 | 排水泵只接市电，输油泵进水 |
| [FAC-11](./11-physical-fault-domains.md) 5.4 | 两个自建可用区共用一座上级变电站 | 共因暂降，仲裁节点与主库同侧 |
| [FAC-12](./12-facility-ops-human-error.md) 5.4 | 跨班次维护窗口，恢复送电落在凌晨 | 交接记录缺步骤号，夜间失误率上升 |
| [FAC-13](./13-hardware-failure-rates.md) 5.3 | 看板上的小样本新型号 | AFR 点估计不带置信区间 |
| [FAC-14](./14-burn-in-acceptance.md) 5.3 | 一批 GPU 节点的上架验收 | r1 全过，r3 与多机 all-reduce 各拦下一台 |
| [FAC-15](./15-repair-rma-spares.md) 5.4 | 按平均故障率备的池子遇上批次失效 | 76 块备件 2.6 天用完 |
| [FAC-16](./16-firmware-bmc-fleet.md) 5.3 | BMC 认证绕过的补丁战役 | 资产库漏掉 16.7% 受影响机器，暂存未激活 |
| [FAC-17](./17-gpu-rack-power-density.md) 5.3 | 8 柜周期摆动让 1,250 A 母线槽热记忆脱扣 | 15 min 均值合格，RMS 铜耗放大 1.25 倍 |
| [FAC-17](./17-gpu-rack-power-density.md) 5.4 | 转柴发期间检查点恢复叠加 +3.6 MW 阶跃 | 单步阶跃超柴发调速器承受线触发低频解列 |
| [FAC-18](./18-gpu-fleet-hardware-failures.md) 5.3 | 48 台备机分摊到 16 个轨优化段致万卡搁浅 | 16 段联合满配率仅 6.1%，18 台完好备机跨段不可借 |
| [FAC-18](./18-gpu-fleet-hardware-failures.md) 5.4 | 未烤机返修卡与单 Bank 8 行重映射耗尽连环回滚 | 首日失效率放大 14.22 倍，第 9 次不可纠正错硬锁死 |
| [FAC-19](./19-power-capacity-supply-chain.md) 5.4 | 变压器晚到一年的园区 | 推迟一年后 30 MW 没有容量可用 |
| [FAC-20](./20-efficiency-sustainability.md) 5.2 | 雷雨季开着 ECO 模式 | STS 翻转叠加跌落，单电源交换机重启 |
| [FAC-20](./20-efficiency-sustainability.md) 5.3 | 需求响应窗口撞上跨区切流 | 窗口内仍差 4 MW |
| [FAC-20](./20-efficiency-sustainability.md) 5.4 | 提温以后冷机跳机 | 各级降载阈值提前到达 |

## 第 6 章 · 共同放大器与演练题

47 起公开案例的触发点大多很小：一次 3 ms 的电压暂降、一个停在 160 A 的整定值、一面被拔掉的配线架。把它们放大成可用区或万卡集群停机的，是下面五种反复出现的结构。

### 6.1 五种放大器

1. **冗余共享同一个会坏的东西**：europe-west2-b 主备 PLC 共用同一组传感器（3.4），Cologix 两套 UPS 接在同一条 EPO 回路上（3.14），europe-west9 一栋楼持有区域 Spanner 三副本中的两个（4.15），蒙特利尔两个边缘可用域只剩一条光缆（4.16），Cloudflare 全部外部连接汇于一面配线架（4.17）。对应 [FAC-11](./11-physical-fault-domains.md) 第 6、9 项和 [FAC-12](./12-facility-ops-human-error.md) 第 11 项。
2. **控制回路或 PLC 这一个点**：AWS EU West 的并机 PLC（3.2），Azure West US 的转换控制系统（3.5），AWS 东京的 AHU PLC（4.2），Azure Australia East 的冷机群控时序（4.5），europe-west4-a 的冷机控制器（4.8）。对应 [FAC-02](./02-ups-generator.md) 第 8 项和 [FAC-08](./08-thermal-ride-through.md) 第 1 项。
3. **检修窗口里的单路运行**：europe-west2-b 的 1N 维护状态（3.4），eqsin 的 B 路计划检修（3.8），Azure West Europe 的单路检修（3.12），GCE us-central1-f 的二路检修（3.13），europe-west4-a 冗余冷源在施工（4.8）。对应 [FAC-12](./12-facility-ops-human-error.md) 第 1–4 项。
4. **潜伏到点才暴露的批次与固件缺陷**：HPE 的通电小时缺陷（5.2），Hacker News 主备盘相隔约 7 小时失效（5.4），Backblaze 同型号 47.2%（5.1），GitHub 同一硬件类别认不到盘（5.8），Titan 返工批次电阻硫化银腐蚀（5.10）。对应 [FAC-13](./13-hardware-failure-rates.md) 第 12 项、[FAC-14](./14-burn-in-acceptance.md) 第 1、10 项和 [FAC-18](./18-gpu-fleet-hardware-failures.md) 第 9 项。
5. **恢复期的放电与再上电冲击**：AWS us-east-1 两次失电相隔 33 分钟（3.1），GCE 2015 反复电池放电丢写缓存（4.12），NERC 事件中约 1,260 MW 几个小时没有回网（3.15），Azure West US 控制系统不一致放慢送电（3.5），Cloudflare PDX-04 合闸时断路器坏件多于备件（3.3）。对应 [FAC-10](./10-natural-hazards-siting.md) 第 7 项、[FAC-20](./20-efficiency-sustainability.md) 第 10 项和 [FAC-08](./08-thermal-ride-through.md) 第 12 项。

![47 起公开案例收拢成五种放大器](assets/21-facility-runbook-index/fig-08.svg)

五种放大器有一个共同点：它们在常态下都不可见。共享件在单线图上画成两路，控制器的单点藏在「主备」两个字后面，单路运行只持续几小时，潜伏缺陷不进 AFR，恢复期的风险出现在事故已经「结束」以后。所以第 1.3 节里那 98 项上线前的检查和 83 项年度审计，比告警中的 44 项更能拦住这几类事故。

### 6.2 把公开事故改成演练题

演练题从放大器出发，用清单项验收，产出是对清单的一次修改。步骤如下：

![把公开事故改成演练题：从放大器出发，用清单项验收](assets/21-facility-runbook-index/fig-09.svg)

1. **选案例**：从第 3–5 章选一起与自己环境同构的事故，写下它的放大器编号和失效的那一道防线。例如 3.13 GCE us-central1-f，放大器 3，防线是窗前巡检读不到电源模块状态。
2. **找同构点**：用对应清单项列出自己环境里的同类对象，例如按 FAC-01 第 4 项列出全部双电源设备与 PSU 状态。
3. **写可证伪的假设和中止条件**：「断开一侧供电后，监控在 60 秒内报出电源冗余丢失；恢复供电后 PSU 自动回到 `OK`」，任一业务指标越过预设门限即中止并回切。
4. **缩小范围注入**：一台非关键服务器、一个插座、一段固定时长，先在检修窗口里做。
5. **用清单项验收并回填**：结果写回对应清单项的判据；复现了隐患就把读法加进窗前核查，例如 FAC-12 第 2 项的「从管理接口读电源模块状态，不只看指示灯」。

```bash
# drill sketch for case 3.13: one dual-PSU server, A-side outlet off for 10 minutes
ipmitool sdr type "Power Supply"     # before: both supplies report ok
# switch off the A-side outlet on the rack PDU, wait 60 s
ipmitool sdr type "Power Supply"     # expect: one supply reports input lost, an alert reaches on-call
# switch the outlet back on, wait 60 s
ipmitool sdr type "Power Supply"     # pass only if the supply returns to ok without manual action
```

10 分钟、60 秒是本篇的建议值。恢复后那一侧仍报禁用或缺失，就在自己环境里复现了 GCE 2016 年的隐患，这台机器在下一次另一路检修时会掉线。演练方法本身见 [SRE-RunBook 的混沌演练篇](https://zyaochen.github.io/sre-runbook/16-chaos-drills/)。

## 第 7 章 · Runbook：设施值班、检修窗口和年度评审怎样用这些清单

以下 12 项按值班、检修窗口、年度评审排列，阈值中未注明出处的是本篇建议值。

- [ ] **告警通知带清单入口**：供电、温度与硬件告警的通知模板附上第 2 章对应的清单项与首条命令；每月抽查 10 条告警，缺入口的超过 1 条则补模板。
- [ ] **首条命令在本环境能跑通**：每季度在每类设备上执行一次第 2 章的首条命令（`ipmitool sdr type "Power Supply"`、`upsc <ups>@<host>`、`smartctl -A /dev/sdX` 等），报错或读不到判据字段的命令数大于 0 时，换成本环境的等价命令并更新清单。
- [ ] **失冷入口计时**：每季度演练一次从进风告警到执行 FAC-08 第 7 项（T1 切流与功率封顶）的过程并计时；超过 FAC-20 第 4 项重算出的到 32 ℃ 分钟数时，把 T1 改为自动触发。
- [ ] **冷机故障码分流**：演练中读一次 `bacrp <id> 3 94 85` 等三类故障位，从跳机告警到判定类别超过 2 分钟（FAC-06 第 9 项的时限）则修点位映射和值班手册。
- [ ] **非常规运行方式通知**：设施进入单路、转柴发或 UPS 转旁路时 15 分钟内通知使用方（FAC-01 第 11 项）；每月用 `snmpget -v2c -c $COMMUNITY $UPS UPS-MIB::upsOutputSource.0` 的时序记录对照通知记录，不一致次数大于 0 则追查。
- [ ] **开窗前调取 29 项**：按第 1.3 节「检修窗口前」一行逐项执行 FAC-12 第 1–10 项、FAC-01 第 2、4、12 项、FAC-04 第 10、11 项与 FAC-17 第 3 项，任一项不通过则不开窗。
- [ ] **放回流量前告警清零**：检修收尾时 BMS、DCIM 与网络监控的未清告警为 0，或每条有书面解释（FAC-12 第 3 项，对照第 3.8 节 eqsin）。
- [ ] **检修中的控制输入**：开窗前列出能让本窗口内在役 UPS、柴发、冷机停机的全部控制输入（EPO、火警联动、群控、PLC），位于第三方区域的数量大于 0 时，与对方确认窗口内暂停相关作业（FAC-12 第 11 项，对照第 3.14 节）。
- [ ] **共享件年度盘点**：每年对每一对「独立」故障域列出共享的楼、变电站、冷源、光缆汇合点和控制回路，共享件数大于 0 的写进容灾文档，并按 FAC-11 第 4.1 节以 β 复算联合可用性。
- [ ] **到点类缺陷预警**：每月汇总 `smartctl -A /dev/sdX` 与 `nvme smart-log /dev/nvmeX` 的通电小时，对照厂商公告阈值（如 32,768、40,000 小时），距阈值不足 90 天的盘数大于 0 时排入升级或替换（FAC-13 第 12 项）。
- [ ] **事故库季度演练**：每季度从第 3–5 章选 1 起事故，按第 6.2 节五步演练一次；报告写明放大器编号、对应清单项和验收结果，没有产出清单修改的演练记为未完成。
- [ ] **年度复审清单与归档新事故**：每年重跑第 1.1 节的盘点命令与 `calc/21.py`，核对总项数和各时机项数；新发生的设施事故在 10 个工作日内按第 3–5 章的格式归档，找不到对应清单项的，在相应篇的清单里新增一项；告警与事故中的项数占比低于 15%（本篇为 44 / 254 = 17.3%）时，检查是否有处置动作还没写进清单。

## 延伸阅读

- 📎 [FAC-00｜索引｜SRE-Facility：地图、篇目与阅读路径](./README.md)：全书四个维度与阅读路径。
- 📎 [FAC-22｜索引｜设施工程算术速查：七组公式、适用条件与复算脚本](./22-facility-arithmetic.md)：第 2 章里被跳过的 `calc/NN.py` 算术项，都在 `tools/arith.py` 里。
- 📎 [FAC-12｜灾害与故障域｜设施运维与人为失误](./12-facility-ops-human-error.md)：第 6 章放大器 3 的完整机制。
- 📎 [NET-21｜索引｜网络排障 Runbook 总表与公开网络事故案例库](https://zyaochen.github.io/sre-network/21-runbook-outage-index/)：网络层的同类索引。
- 📎 [SRE-RunBook 第 3 篇：故障域](https://zyaochen.github.io/sre-runbook/03-failure-domains/)、[第 16 篇：混沌演练](https://zyaochen.github.io/sre-runbook/16-chaos-drills/)、[第 27 篇：Runbook 索引](https://zyaochen.github.io/sre-runbook/27-runbook-index/)：方法层面的相关故障、演练组织与清单索引。
- 📎 [CTL-17 功率封顶控制](https://zyaochen.github.io/sre-control/17-power-capping-control/)：FAC-08 第 7 项里功率封顶的控制器一侧。

## 参考文献

[1] Amazon Web Services. Summary of the AWS Service Event in the US East Region (2012) [https://aws.amazon.com/message/67457/](https://aws.amazon.com/message/67457/)

[2] Amazon Web Services. Summary of the Amazon EC2, Amazon EBS, and Amazon RDS Service Event in the EU West Region (2011) [https://aws.amazon.com/message/2329B7/](https://aws.amazon.com/message/2329B7/)

[3] Matthew Prince. Post mortem on the Cloudflare Control Plane and Analytics Outage, Cloudflare Blog (2023) [https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)

[4] Google Cloud. Multiple services were experiencing issues in the europe-west2 region, Incident Report (2026) [https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)

[5] Microsoft Azure. Post Incident Review – Power event impacting multiple services – West US, Tracking ID _SVS-5_G (2026) [https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G](https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G)

[6] Microsoft Azure. Post Incident Review – Services impacted after zonal power issue – South Central US, Tracking ID CNF4-N_0 (2024) [https://azure.status.microsoft/en-us/status/history/?trackingId=CNF4-N_0](https://azure.status.microsoft/en-us/status/history/?trackingId=CNF4-N_0)

[7] Monnit. Service Outage: October 5, 2026, Monnit Status Page (2026) [https://status.monnit.com/issues/6ac4148c2318dc6837e94928](https://status.monnit.com/issues/6ac4148c2318dc6837e94928)

[8] Wikimedia Foundation. Incidents/2018-10-15 eqsin-power, Wikitech (2018) [https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)

[9] Wikimedia Foundation. Incidents/20190115-PDU-fuses-blown, Wikitech (2019) [https://wikitech.wikimedia.org/wiki/Incidents/20190115-PDU-fuses-blown](https://wikitech.wikimedia.org/wiki/Incidents/20190115-PDU-fuses-blown)

[10] Amazon Web Services. Summary of the AWS Service Event in the Sydney Region (2016) [https://aws.amazon.com/message/4372T8/](https://aws.amazon.com/message/4372T8/)

[11] Google Cloud. Multiple GCP services impacted in the europe-west3-c zone, Incident Report e3yQSE1ysCGjCVEn2q1h (2024) [https://status.cloud.google.com/incidents/e3yQSE1ysCGjCVEn2q1h](https://status.cloud.google.com/incidents/e3yQSE1ysCGjCVEn2q1h)

[12] Microsoft Azure. Post Incident Review: Single zone power event – West Europe, Tracking ID 6S_Q-JT8 (2023) [https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)

[13] Google Cloud. Google Compute Engine Incident #16017 (2016) [https://status.cloud.google.com/incident/compute/16017](https://status.cloud.google.com/incident/compute/16017)

[14] Cologix. Customer incident notice to MIN customers, Ticket 1879022, customer-forwarded RFO archived on the mice-discuss mailing list (2026) [https://lists.micemn.net/hyperkitty/list/mice-discuss@lists.micemn.net/message/UHV7GX3J47EQJEHYDBRR44ZMBITSQMDU/attachment/12/2026.08.10MINFacilityUPSIssue.pdf](https://lists.micemn.net/hyperkitty/list/mice-discuss@lists.micemn.net/message/UHV7GX3J47EQJEHYDBRR44ZMBITSQMDU/attachment/12/2026.08.10MINFacilityUPSIssue.pdf)

[15] North American Electric Reliability Corporation. Incident Review: Considering Simultaneous Voltage-Sensitive Load Reductions, Wayback Machine snapshot (2025) [https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)

[16] North American Electric Reliability Corporation. Incident Review: Voltage-Sensitive Crypto Load Reductions, Wayback Machine snapshot (2026) [https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)

[17] Joint Legislative Audit and Review Commission. Data Centers in Virginia, JLARC Report 598 (2024) [https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)

[18] Veerendra Mulay. Learning Lessons at the Prineville Data Center, Open Compute Project (2011) [https://www.opencompute.org/news/learning-lessons-at-the-prineville-data-center/](https://www.opencompute.org/news/learning-lessons-at-the-prineville-data-center/)

[19] Amazon Web Services. Summary of the Amazon EC2 and Amazon EBS Service Event in the Tokyo (AP-NORTHEAST-1) Region (2019) [https://aws.amazon.com/message/56489/](https://aws.amazon.com/message/56489/)

[20] Microsoft Azure. Post Incident Review – Datacenter cooling event – East US 2, Tracking ID NMB2-ND0 (2022) [https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0](https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0)

[21] Google Cloud. Multiple Cloud products experiencing elevated error rates, latencies or service unavailability in europe-west2, Incident Report fmEL9i2fArADKawkZAa2 (2022) [https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2)

[22] Oracle Cloud Infrastructure. Multiple Services, UK South (London), CN-764094, OCI Status incident record (2022) [https://ocistatus.oraclecloud.com/api/v2/incidents/ocid1.oraclecloudincident.oc1.phx.amaaaaaavwew44aa7zoskanlspjh4ll6wxhwxrbkbed4d4cnupxexzqzvlyq.json](https://ocistatus.oraclecloud.com/api/v2/incidents/ocid1.oraclecloudincident.oc1.phx.amaaaaaavwew44aa7zoskanlspjh4ll6wxhwxrbkbed4d4cnupxexzqzvlyq.json)

[23] Microsoft Azure. Post Incident Review – Services impacted after power/cooling issue – Australia East, Tracking ID VVTQ-J98 (2023) [https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)

[24] OVHcloud. Hébergements web : retour sur l'incident du 29 juin 2017 (2017) [https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/](https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/)

[25] NSF NCAR ARC Daily Bulletin. Degraded Cheyenne network performance requiring near-term maintenance (2023) [https://arc.ucar.edu/articles/479](https://arc.ucar.edu/articles/479)

[26] NSF NCAR ARC Daily Bulletin. As Cheyenne limps to the finish line, move to Derecho now (2023) [https://arc.ucar.edu/articles/572](https://arc.ucar.edu/articles/572)

[27] Google Cloud. Google Cloud VMware Engine, Google Cloud NetApp Volumes, and Bare Metal Solutions Service Outage in europe-west4-a Due to a Cooling Failure, Incident Report (2026) [https://status.cloud.google.com/incidents/3BvH3LVGcupoYqV6F4Nw](https://status.cloud.google.com/incidents/3BvH3LVGcupoYqV6F4Nw)

[28] Bureau d'enquêtes et d'analyses sur les risques industriels (BEA-RI). Rapport d'enquête sur l'incendie au sein du centre de stockage de données OVH situé à Strasbourg (67) le 10 mars 2021 (2022) [https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)

[29] 과학기술정보통신부 (Ministry of Science and ICT, Korea). 디지털서비스 장애 원인 조사결과 발표 등 – 부처 브리핑 (2022) [https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)

[30] BBC News. Fire Drill Knocks ING Bank's Data Centre Offline (2016) [https://www.bbc.com/news/technology-37337868](https://www.bbc.com/news/technology-37337868)

[31] Google Cloud. Google Compute Engine Incident #15056 (2015) [https://status.cloud.google.com/incident/compute/15056](https://status.cloud.google.com/incident/compute/15056)

[32] Microsoft Azure. South Central US – Preliminary RCA, Azure Status History, Wayback Machine snapshot of 2018-09-11 (2018) [https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)

[33] さくらインターネット. 9月06日03時08分頃に発生した地震による弊社サービスへの影響について (2018) [https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776)

[34] さくらインターネット. 障害発生のお知らせ：さくらの専用サーバ 石狩リージョン 第2ゾーンの一部 (2018) [https://support.sakura.ad.jp/mainte/mainteentry.php?id=24775](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24775)

[35] Google Cloud. Multiple Google Cloud services in the europe-west9-a zone are impacted, Incident Report dS9ps52MUnxQfyDGPfkY (2023) [https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)

[36] Google Cloud. Google Cloud Interconnect in Montreal, Canada is experiencing availability issues, Incident Report ZQFpiLgvHB7a7Ua7o26T (2023) [https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)

[37] Cloudflare. Cloudflare Dashboard and API Outage on April 15, 2020, Cloudflare Blog (2020) [https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)

[38] Andy Klein. CSI: Backblaze—Dissecting 3TB Drive Failure, Backblaze Blog (2015-04-15) [https://www.backblaze.com/blog/3tb-hard-drive-failure/](https://www.backblaze.com/blog/3tb-hard-drive-failure/)

[39] Hewlett Packard Enterprise. Customer Bulletin a00092491en_us: Critical Firmware Upgrade Required for Certain HPE SAS Solid State Drive Models to Prevent Drive Failure at 32,768 Hours of Operation (2019) [https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)

[40] Hewlett Packard Enterprise. Customer Bulletin a00097382en_us: Critical Firmware Upgrade Required for Certain HPE SAS Solid State Drive Models to Prevent Drive Failure at 40,000 Hours of Operation (2020) [https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)

[41] Harish Dattatraya Dixit et al. Silent Data Corruptions at Scale, arXiv:2102.11245 (2021) [https://arxiv.org/abs/2102.11245](https://arxiv.org/abs/2102.11245)

[42] Hacker News. Tell HN: HN Moved from M5 to AWS, discussion thread with comments by the site moderators (2022) [https://news.ycombinator.com/item?id=32030400](https://news.ycombinator.com/item?id=32030400)

[43] Hacker News. HN is up again, discussion thread with comments by the site moderators and the hosting provider (2022) [https://news.ycombinator.com/item?id=32026571](https://news.ycombinator.com/item?id=32026571)

[44] Wikimedia Foundation. Incidents/2019-02-13 cloudvps, Wikitech (2019) [https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps](https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps)

[45] Wikimedia Foundation. Incidents/20141106-Labstore, Wikitech (2014) [https://wikitech.wikimedia.org/wiki/Incidents/20141106-Labstore](https://wikitech.wikimedia.org/wiki/Incidents/20141106-Labstore)

[46] Wikimedia Phabricator. T247787: investigate pc1008 for possible hardware issues / performance under high load (2020) [https://phabricator.wikimedia.org/T247787](https://phabricator.wikimedia.org/T247787)

[47] Wikimedia Foundation. Incidents/2020-03-19 parsercache, Wikitech (2020) [https://wikitech.wikimedia.org/wiki/Incidents/2020-03-19_parsercache](https://wikitech.wikimedia.org/wiki/Incidents/2020-03-19_parsercache)

[48] Scott Sanders. January 28th Incident Report, GitHub Blog (2016) [https://github.blog/news-insights/the-library/january-28th-incident-report/](https://github.blog/news-insights/the-library/january-28th-incident-report/)

[49] Red Hat. RHSA-2018:0093 - Security Advisory: microcode_ctl security update (2018) [https://access.redhat.com/errata/RHSA-2018:0093](https://access.redhat.com/errata/RHSA-2018:0093)

[50] Microsoft. KB4078130: Update to disable mitigation against Spectre, Variant 2 (2018) [https://support.microsoft.com/help/4078130](https://support.microsoft.com/help/4078130)

[51] Chetan Mishra, Luigi Vanfretti, Jaime Delaree, T. J. Purcell, Kevin D. Jones. Understanding the inception of 14.7 Hz oscillations emerging from a data center, Sustainable Energy, Grids and Networks 43, 101735 (2025) [https://doi.org/10.1016/j.segan.2025.101735](https://doi.org/10.1016/j.segan.2025.101735)

[52] Energy Systems Integration Group (ESIG) Large Loads Task Force. Large Load Disturbance Events (2026) [https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)

[53] George Ostrouchov et al. GPU Lifetimes on Titan Supercomputer: Survival Analysis and Reliability, SC20 / OSTI 1771896 (2020) [https://www.osti.gov/biblio/1771896](https://www.osti.gov/biblio/1771896)

[54] Imbue Team. From bare metal to a 70B model: infrastructure set-up and scripts (2024) [https://imbue.com/research/70b-infrastructure/](https://imbue.com/research/70b-infrastructure/)

---

上一篇：[FAC-20｜AI 设施｜能效与可持续：PUE、WUE、碳强度口径与需求响应](./20-efficiency-sustainability.md) · [目录](./README.md) · 下一篇：[FAC-22｜索引｜设施工程算术速查：七组公式、适用条件与复算脚本](./22-facility-arithmetic.md)
