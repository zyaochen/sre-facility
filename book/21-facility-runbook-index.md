# FAC-21｜索引｜设施排障 Runbook 总表与公开设施事故案例库

> 本篇把全书前 20 篇正文与 FAC-22 的检查清单按四个维度与五个使用时机重新编目，抽出每份清单的首条终端命令；并将各篇第 5 章的 47 起公开案例按失效模式归档，标出失守防线与五种共同放大器。
>
> 多数设施防线在选址、验收与检修开窗前定型，告警响起时能直接执行的条目占比有限。文中公开资料核对于 2026 年 12 月。

## 核心结论

- **全书 22 份清单、266 项**：正文 FAC-01–20 共 20 份、241 项（供电、制冷、灾害与故障域、硬件机群各 48 项，AI 设施 49 项），加 [FAC-22](./22-facility-arithmetic.md) 的 13 项和本篇第 7 章 12 项，共 266 项，由第 1.1 节脚本在仓库根目录实数得到。
- **告警中直接可用的仅 44 项**：正文加 FAC-22 共 254 项按主时机归类为：复盘与年度审计 83 项、选址与设计评审 64 项、告警与事故中 44 项、投运与验收 34 项、检修窗口前 29 项。
- **供电事故多坏在控制与末端**：14 起站内供电事故中，4 起坏在控制回路或 PLC，5 起坏在断路器、熔断器、整定值与电源模块等末端。例如 Google Cloud europe-west2-b（2026）主备 PLC 共用同一组上游欠压传感器而未启柴发[[4]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)；Azure West Europe（2023）两台 PDU 断路器停在测试遗留的 160 A（设计值 380 A）[[12]](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)。
- **失冷到首批设备关机在几十分钟量级**：Azure South Central US（2018）雷击电压骤升停掉机械制冷，47 分钟后存储服务器热关机[[32]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)；Google Cloud europe-west2-a（2022）热浪中多套冗余冷却同时失效，212 分钟后主动关停服务器[[21]](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2)。
- **潜伏缺陷在检修、到点或重启时集中暴露**：HPE 2019 年公告指出，固件早于 HPD8 的部分 SAS SSD 通电满 32,768 小时失效，同批盘可能几乎同时故障[[39]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)；GCE us-central1-f（2016）一次 UPS 测试静默禁用了路由设备一侧电源模块，35 天后另一路检修时整机掉电[[13]](https://status.cloud.google.com/incident/compute/16017)。

本篇不新增机制，按维度重排清单与案例：电力连续性在第 3 章，热余量在第 4 章前半，物理故障域分散在第 3 章检修案例与第 4 章后半，硬件可靠性在第 5 章；第 6 章归纳横跨四维的五种放大器。

![全书 22 份清单 266 项，前四个阶段各 48 项](assets/21-facility-runbook-index/fig-01.svg)

| 章节 | 核心问题 | 组织方式 | 入口工具 |
|---|---|---|---|
| 第 1 章 | 有多少清单、何时调用 | 按四维与五时机重排 254 项 | 盘点脚本、`calc/21.py` |
| 第 2 章 | 告警响后首敲哪条命令 | 各清单首条可执行命令 | ipmitool、Redfish、BACnet、smartctl |
| 第 3 章 | 供电冗余在哪失守 | 控制回路、末端、保护与并网振荡 | FAC-01–04、12、17、19、20 清单 |
| 第 4 章 | 失冷与灾害如何穿破冗余 | 热缓冲、整楼断电、共享路径 | FAC-05–11 清单 |
| 第 5 章 | 批次、固件与维修卡在哪 | 潜伏缺陷、完整链路卡点 | FAC-13–16、18 清单 |
| 第 6 章 | 共性放大器与演练改造 | 五种放大器 | 演练五步 |
| 第 7 章 | 值班、开窗与年审如何使用 | 按时机调用 | 12 项检查 |

## 第 1 章 · 清单盘点：22 份清单、266 项，按维度和时机索引

FAC-01–19 各 12 项，FAC-20 与 FAC-22 各 13 项。同一份清单混有选址、验收与值班条目，按篇号检索会拖慢应急响应。

### 1.1 用脚本数清单

全书清单项统一以 `- [ ] ` 开头，`tools/check_book.py` 按此计数。在仓库根目录运行下述命令，按 H1 阶段名汇总：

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

正文 20 份共 241 项（4 × 48 + 49），均 12.05 项；除本篇 12 项外，第 1.2–1.3 节索引正文与 FAC-22 共 254 项。

### 1.2 按四个维度索引

前 16 篇按四维各 4 篇（各 48 项），AI 设施四篇跨维度拆分如下（单项可归两维）：

| 维度 | 主清单 | 项数 | AI 设施相关项 | 核心核验问题 | 事故章节 |
|---|---|---|---|---|---|
| 电力连续性 | [FAC-01](./01-power-chain.md)–[FAC-04](./04-tier-availability-math.md) | 48 | FAC-17（2–7、10–12）、19（1–11）、20（7–13）（27 项） | 失一路后幸存路负载率是否在 100% 以下 | 第 3 章 |
| 热余量 | [FAC-05](./05-air-cooling-airflow.md)–[FAC-08](./08-thermal-ride-through.md) | 48 | FAC-17（2、8、9）、18（5、9）、20（1、2、4–6）（10 项） | 失冷后几分钟到 32 ℃，降载是自动还是人工 | 第 4 章前半 |
| 物理故障域 | [FAC-09](./09-fire-suppression.md)–[FAC-12](./12-facility-ops-human-error.md) | 48 | FAC-17（1）、18（10、12）、19（6、12）（5 项） | 两故障域共享哪栋楼、变电站或光缆 | 第 4 章后半、第 3 章检修 |
| 硬件可靠性 | [FAC-13](./13-hardware-failure-rates.md)–[FAC-16](./16-firmware-bmc-fleet.md) | 48 | FAC-18（1–12）、20（5）（13 项） | 同冗余组是否同批次、同固件、同通电小时 | 第 5 章 |

![四个维度各有 48 项主清单，AI 设施篇多落在电力](assets/21-facility-runbook-index/fig-02.svg)

AI 设施篇偏向电力（27 项）与硬件机群（13 项），源于百千瓦机柜改写了配电与并网边界，万卡串联放大了板卡、光模块与分域备机约束。热余量 10 项覆盖高密排残余风冷、冷板流量与提温变更：FAC-20 第 4 项要求提温前按 FAC-08 斜率重算到 32 ℃ 的分钟数，少于 3 分钟则把降载改为自动执行。

### 1.3 按五个使用时机索引

每项只归入主执行时机（季检归年审、灾害预警归告警中、收尾核验归开窗前），逐项映射见 `calc/21.py` 的 `TIMING` 表：

```text
== 3. Items by timing
  A 选址与设计评审: 64 items in 16 lists
  B 投运与验收: 34 items in 13 lists
  C 检修窗口前: 29 items in 11 lists
  D 告警与事故中: 44 items in 15 lists
  E 复盘与年度审计: 83 items in 19 lists
  classified: 254 items (FAC-01..20 and FAC-22)
```

| 时机 | 项数 | 主要清单 | 典型动作 |
|---|---|---|---|
| 选址与设计评审 | 64 | FAC-22（全）；19（1–6、8、11–12）；04（1–5、7）；11（1–3、5、8–9）；18（10、12） | 核对 Tier 阶段、洪水位、上级变电站与分域备机，`tools/arith.py` 复算 |
| 投运与验收 | 34 | FAC-14（全）；07（1–4）；17（1–2、4）；18（4–5、7）；08（5–6） | 核对固件与通电小时、24 h 烤机与线速压测、荷载与液冷保压冲洗 |
| 检修窗口前 | 29 | FAC-12（1–10）；16（5–8、12）；01（2、4、12）；04（10–11）；17（3） | 核对整定值与合并负载、同源机柜排空、清告警、查 PSU 冗余与浸泡期 |
| 告警与事故中 | 44 | FAC-06（6–12）；08（7–12）；15（2–7）；17（6–7、10、12）；18（2–3、11） | 冷机故障码分流、T1–T5 降载、电源架封顶、转柴发斜率闭锁、Xid 摘除 |
| 复盘与年度审计 | 83 | FAC-02（1–4、6–7、10–12）；13（1–5、8、12）；09（1–3、5–6、11–12）；15（1、8–12）；18（1、6、8–9） | 电池容量测试、AFR 与千节点天率、探测覆盖、备件水位、柠檬机建档 |

![254 项检查按时机分，告警中直接可用的只有 44 项](assets/21-facility-runbook-index/fig-03.svg)

选址评审（64 项）与投运验收（34 项）合计 98 项，占 38.6%，多数防线在上线前已定型。告警中 44 项里有 26 项集中在 FAC-06、08、15、17、18，传统供电四篇仅 4 项：供电告警响后多只能确认与通知，真正的防线在开窗前 29 项与年度审计。

## 第 2 章 · 每份清单先敲哪条命令

首条只读命令能在几秒内排除一类假设。下表按各篇清单顺序取首条含终端命令或可读数据点的条目，跳过 `calc/NN.py` 算术项（已收进 `tools/arith.py`），无命令的写首条动作；命令均原样摘自原篇并合为单行。

告警触发后按来源分三支入口。供电类：[FAC-02](./02-ups-generator.md) 第 9 项（`upsSecondsOnBattery` 超接力预算而柴发未合闸即最高级通知）、[FAC-01](./01-power-chain.md) 第 4 项、[FAC-03](./03-rack-power-budget.md) 第 12 项（跳闸先查对侧）。热类：[FAC-08](./08-thermal-ride-through.md) 第 7 项（进风中位数 ≥ 28 ℃ 持续 15 s）、[FAC-06](./06-chillers-heatwave.md) 第 9 项（读故障码）、[FAC-07](./07-liquid-cooling.md) 第 11 项（漏液先电后水）。硬件类：[FAC-13](./13-hardware-failure-rates.md) 第 6 项、[FAC-15](./15-repair-rma-spares.md) 第 4 项（隔离前容量预检）、[FAC-16](./16-firmware-bmc-fleet.md) 第 9 项（KEV 命中 24 h 内盘点受影响台数）。

![告警按来源分三支，各有一份清单的入口项](assets/21-facility-runbook-index/fig-04.svg)

### 2.1 供电（FAC-01–04）

| 篇目 | 项 | 首条命令或动作 | 判据与动作 |
|---|---|---|---|
| [FAC-01](./01-power-chain.md) | 4 | `ipmitool sdr type "Power Supply"` | PSU `Status.Health` 非 `OK` 或 `LineInputStatus` 为 `LossOfInput`/`OutOfRange` 即单电源，维护前修复或迁移 |
| [FAC-02](./02-ups-generator.md) | 1 | 读 `UPS-MIB::upsOutputSource.0` | `bypass(4)` 为直连市电（切换约 10 ms）；需 0 ms 切换的负载确认处于双变换或 PFC 旁路 |
| [FAC-03](./03-rack-power-budget.md) | 3 | 读 `/redfish/v1/PowerEquipment/RackPDUs/{id}/Branches/{id}` 的 `BreakerState` | 任一 `Tripped` 即告警；不可管 PDU 记为盲区，检修前人工逐支核对 |
| [FAC-04](./04-tier-availability-math.md) | 1 | 在 Uptime 或 TIA-942 公示名录核对证书 | 仅持设计认证（TCDD）或自称 Tier 3.5 按未验证拓扑待之，索要带假负载拉闸报告 |

FAC-01 第 2 项的 `load_after_loss` 对应 `python3 tools/arith.py afterloss <ρ> <k>`，超 100% 不放行单路检修。

### 2.2 制冷（FAC-05–08）

| 篇目 | 项 | 首条命令或动作 | 判据与动作 |
|---|---|---|---|
| [FAC-05](./05-air-cooling-airflow.md) | 3 | 定时拉取 Redfish `ThermalMetrics` 的 `Intake` 温度 | $`\text{RCI}_{\text{HI}}`$ < 96% 列整改，超允许上限当日排查 |
| [FAC-06](./06-chillers-heatwave.md) | 1 | `facility:cooling_load_kw:sum / ((count(bacnet_chiller_available == 1) - 1) * facility:chiller_derated_cap_kw:min)` | 按近 5 年屋顶最高进风折算后 > 0.95，入夏前洗翅片、校高温套件或冻结上架 |
| [FAC-07](./07-liquid-cooling.md) | 7 | `curl -sk -u "$BMC_USER:$BMC_PASS" https://<cdu-bmc>/redfish/v1/ThermalEquipment/CDUs/1/Filters/1` | 端差恶化超 +2 ℃ 或主滤芯 `Flow / ΔP` 下滑超 15%，在线切备用滤芯 |
| [FAC-08](./08-thermal-ride-through.md) | 3 | `ipmitool -I lanplus -H "$BMC_IP" -U "$BMC_USER" -P "$BMC_PASS" sdr type Temperature` | 出厂 42 ℃/47 ℃ 为盲区；`UpperCaution` 下调至 33–35 ℃，编排层按 28/31/34/37/40 ℃ 分级接管 |

FAC-06 第 9 项故障码分流：`bacrp <id> 3 6 85`（电压暂降）、`3 92 85`（冷凝高压）、`3 94 85`（高温进水闭锁），三类处置路径不同。

### 2.3 灾害与故障域（FAC-09–12）

| 篇目 | 项 | 首条命令或动作 | 判据与动作 |
|---|---|---|---|
| [FAC-09](./09-fire-suppression.md) | 1 | 最远采样孔吹烟测试 | 吸气式传输超 60 秒即调管网或分区 |
| [FAC-10](./10-natural-hazards-siting.md) | 7 | `upsc <ups>@<host>` | 查 `ups.status`（OL/OB）、`battery.charge` 与 `battery.runtime`；放电后未充满风险写入交接 |
| [FAC-11](./11-physical-fault-domains.md) | 1 | `aws ec2 describe-availability-zones --query "AvailabilityZones[].{Name:ZoneName,ID:ZoneId}"` | 缺 AZ ID 或 physicalZone 逐条补齐；主备同物理区当周迁移（第 2 项） |
| [FAC-12](./12-facility-ops-human-error.md) | 1 | 从保护装置读在役路各断路器整定值并核对 SCP 表 | 合并负载超实际整定值 80% 则不开窗 |

### 2.4 硬件机群（FAC-13–16）

| 篇目 | 项 | 首条命令或动作 | 判据与动作 |
|---|---|---|---|
| [FAC-13](./13-hardware-failure-rates.md) | 6 | `smartctl -A /dev/sdX` | 查 5、187、188、197、198 与 9 号属性；前五项非 0 列入观察 |
| [FAC-14](./14-burn-in-acceptance.md) | 1 | `smartctl -i`、`smartctl -A`、`nvme smart-log` | 命中公告范围上线前统一升级；按（阈值 − 通电小时）÷ 24 算余日，不足 90 天优先 |
| [FAC-15](./15-repair-rma-spares.md) | 2 | `stressapptest -s 10800 -M <可用内存 MB>` | 误报机回池前加压 3 h；同信号 30 天复发超 10% 则设为必经步骤 |
| [FAC-16](./16-firmware-bmc-fleet.md) | 1 | Redfish `FirmwareInventory`（`rf_firmware_inventory.py` 等） | BMC 不可达或缺字段单列；覆盖率 < 99% 先修清单再升级 |

### 2.5 AI 设施与索引卷（FAC-17–20、FAC-22）

| 篇目 | 项 | 首条命令或动作 | 判据与动作 |
|---|---|---|---|
| [FAC-17](./17-gpu-rack-power-density.md) | 5 | `cmsh -c "device; powershelfoverview"` | ORv3 51 V 跌破 46 V（54 V 跌破 52 V）或同架 PSU 电流差 > 15% 即告警重插更换 |
| [FAC-18](./18-gpu-fleet-hardware-failures.md) | 3 | `nvidia-smi -q -d ROW_REMAPPER` | `Pending == 1` 自动重置生效，`Failure == 1` 或单 Bank 8 行耗尽立即下线 RMA |
| [FAC-19](./19-power-capacity-supply-chain.md) | 1 | `python3 tools/arith.py trigger <g> <L>`（FAC-22 第 13 项） | 利用率超 $`u^*`$ 而下期未立项的园区列入风险清单上报 |
| [FAC-20](./20-efficiency-sustainability.md) | 6 | `ipmitool -I lanplus -H $BMC -U $USER -P $PASS sdr type Temperature \| grep -i inlet` | 超 27 ℃ 服务器占比 > 1% 时暂停提温 |
| [FAC-22](./22-facility-arithmetic.md) | 1 | `python3 tools/arith.py nplus <N> <r>` | 结果乘 0.9 红线；实测单模块超线时补模块或迁负载 |

FAC-04、09、12 无终端命令（靠证书、吹烟与现场读整定值），FAC-19 仅引复算脚本；读数在纸面与现场，监控拉不到。

## 第 3 章 · 公开事故库（一）：供电链与切换失败

本章收 19 起（站内 14 起、电网侧 5 起）。站内 14 起里冗余设备大多在场，失守集中在控制回路/PLC（4 起：3.2、3.4、3.5、3.14）、配电末端（5 起：3.7–3.9、3.12–3.13）、保护越界（2 起：3.3、3.10）、柴发/电池未接住（2 起：3.1、3.6）及电弧波及制冷（1 起：3.11），其中 4 起发生于单路检修或单路运行期间（3.4、3.8、3.12、3.13）。每节仅保留原篇核对事实与标签。

![14 起站内供电事故，9 起坏在控制回路和配电末端](assets/21-facility-runbook-index/fig-05.svg)

### 3.1 【公开事故】AWS us-east-1，2012-06-29：两次失电，发电机都没接上

雷暴中 19:24 首次失电，一个机房的发电机全部启动但均未输出稳定电压；相隔 33 分钟后 19:57 再次失电仍未切上，20:04 服务器开始掉电，20:24 恢复供电，约 7% 的 us-east-1 EC2 实例受影响[[1]](https://aws.amazon.com/message/67457/)。失效防线：柴发投入与切换判据（复盘未给出根因）。详见 [FAC-01](./01-power-chain.md) 第 5.1 节。

### 3.2 【公开事故】AWS EU West，2011-08-07：一台 PLC 没把发电机并上

110 kV 变压器故障后，一台 PLC 未完成部分发电机并网，AWS 判断其检测到大型接地故障；UPS 放完致该区近乎全部 EC2 与 58% 的 EBS 卷失电，从 10:41 起历时 73 分钟人工同步恢复部分发电机[[2]](https://aws.amazon.com/message/2329B7/)。失效防线：并机所依赖的那一台单点 PLC。详见 [FAC-01](./01-power-chain.md) 第 5.2 节。

### 3.3 【公开事故】Cloudflare PDX-04，2023-11-02：接地故障保护停掉全部柴发

一路市电因计划外检修停电，运营商启动柴发补缺口但未通知客户；约 11:40 UTC 变压器接地故障触发保护停掉全部柴发，两路市电与 10 台发电机全部离线，标称约 10 分钟的电池约 4 分钟即失效[[3]](https://blog.cloudflare.com/post-mortem-on-cloudflare-control-plane-and-analytics-outage/)。11:40 后站内经过为未获运营商确认的推测；恢复时损坏断路器多于现场备件。失效防线：保护动作范围与非常规运行方式通报。详见 [FAC-01](./01-power-chain.md) 第 5.3 节。

### 3.4 【公开事故】Google Cloud europe-west2-b，2026-10-20：PLC 认为市电还在

B 路检修处于单路（1N）状态时，A 路因外部电缆故障失电；主备 PLC 采用同一逻辑且共用进线断路器上游欠压传感器、不查断路器位置，均未发出柴发启动命令，约 5 分钟 UPS 后备耗尽，主要影响在 6 小时 8 分钟内解除[[4]](https://status.cloud.google.com/incidents/Xs2XTHzAVC9YnafnPyzj)。失效防线：柴发启动判据（主备 PLC 构成同一共因）。详见 [FAC-02](./02-ups-generator.md) 第 5.1 节。

### 3.5 【公开事故】Azure West US，2026-02-07：柴发启动了，负载没转过去

现场变压器故障切断市电，柴发按设计启动但控制系统级联故障阻断了自动转换；07:54 故障、07:58 用户受影响，215 分钟后才全部转由柴发供电[[5]](https://azure.status.microsoft/en-us/status/history/?trackingId=_SVS-5_G)。失效防线：转换控制系统，且状态不一致进一步拖慢送电。详见 [FAC-02](./02-ups-generator.md) 第 5.2 节。

### 3.6 【公开事故】Azure South Central US，2024-12-26：转柴发途中电池故障

埋地高压线路接地短路，三个数据大厅中有两个转柴发成功，第三个在转换途中出现 UPS 电池故障（形态未披露）导致负载掉电；完成安全评估后历时 136 分钟全部恢复[[6]](https://azure.status.microsoft/en-us/status/history/?trackingId=CNF4-N_0)。失效防线：仅需撑几十秒的接力期电池。详见 [FAC-02](./02-ups-generator.md) 第 5.3 节。

### 3.7 【公开事故】Monnit，2026-10-05：备用路上同一位置的断路器也跳了

机柜 PDU 过载跳开一个断路器，负载转至备用路后同位断路器再次跳闸，网络设备失电，报告将原因写为负载不均；68 分钟后服务在备用数据中心恢复[[7]](https://status.monnit.com/issues/6ac4148c2318dc6837e94928)。失效防线：常态负载超出单侧回路承载且跳前无告警。详见 [FAC-03](./03-rack-power-budget.md) 第 5.1 节。

### 3.8 【公开事故】Wikimedia eqsin，2018-10-14：A 路断路器静默跳开，两天后 B 路检修

A 路计划检修后，一个机柜内断路器仍处于跳开状态，站点在告警未清时放回 DNS；47 h 59 min 后 B 路按计划失电导致全黑 2 h 10 min，现场复位断路器后恢复[[8]](https://wikitech.wikimedia.org/wiki/Incidents/2018-10-15_eqsin-power)。失效防线：不可管理 PDU 的支路状态盲区与放流前未清告警。详见 [FAC-03](./03-rack-power-budget.md) 第 5.2 节。

### 3.9 【公开事故】Wikimedia eqiad，2019-01-15：PDU 一侧失去一相

A3 机柜 B 侧 PDU 失去至少一相（报告标题记为熔断器熔断），9 台主机掉线，其中包括两台影响多个内部服务的数据库代理，报告未说明主机为何在一侧失相时掉线[[9]](https://wikitech.wikimedia.org/wiki/Incidents/20190115-PDU-fuses-blown)。失效防线：PDU 功率指标未进监控且代理集中在同一机柜。详见 [FAC-03](./03-rack-power-budget.md) 第 5.3 节。

### 3.10 【公开事故】AWS Sydney，2016-06-04：长电压暂降让 DRUPS 倒灌耗尽

区域变电站故障引发漫长电压暂降，隔离断路器未能及时跳开，DRUPS 飞轮储能倒灌入电网耗尽，两条供电列同时掉电；81 分钟恢复供电，575 分钟近乎全部实例恢复[[10]](https://aws.amazon.com/message/4372T8/)。失效防线：长暂降下隔离断路器迟跳与双列采用同款 DRUPS。详见 [FAC-04](./04-tier-availability-math.md) 第 5.1 节。

### 3.11 【公开事故】Google Cloud europe-west3-c，2024-10-23：一台 PDU 电弧同时伤到制冷

PDU 电弧闪络致部分失电并波及制冷；141 分钟后主动下电，202 分钟人工复电，459 分钟（7 h 39 min）结案[[11]](https://status.cloud.google.com/incidents/e3yQSE1ysCGjCVEn2q1h)。失守防线：配电与制冷物理隔离。见 [FAC-04](./04-tier-availability-math.md) 5.2。

### 3.12 【公开事故】Azure West Europe，2023-01-18：单路检修撞上 160 A 遗留整定值

单路维护时另一路两台 PDU 断路器跳闸，整定值停在热测遗留 160 A（应设 380 A）；首存储单元 16 分钟恢复，另一单元因 ToR BGP 手工恢复拖至 206 分钟[[12]](https://azure.status.microsoft/en-us/status/history/?trackingId=6S_Q-JT8)。失守防线：开窗前未核对在役路整定值。见 [FAC-12](./12-facility-ops-human-error.md) 5.1。

### 3.13 【公开事故】Google Compute Engine us-central1-f，2016-08-22：35 天前的测试留下静默隐患

UPS 维护使路由设备静默禁用一侧电源模块，监控与巡检均未发现；35 天后停二路致关机，区内外交连中断 25 分钟[[13]](https://status.cloud.google.com/incident/compute/16017)。失守防线：窗前巡检未读模块管理状态。见 [FAC-12](./12-facility-ops-human-error.md) 5.2。

### 3.14 【公开事故】Cologix MIN1，2026-08-06：一条遗留 EPO 回路接到两套 UPS

业主共享电气间作业误触面板，接通同时连两套 UPS 的遗留远程 EPO 致全离线；55 分钟复电，22 h 46 min 拆线（来源为邮件列表转发通报）[[14]](https://lists.micemn.net/hyperkitty/list/mice-discuss@lists.micemn.net/message/UHV7GX3J47EQJEHYDBRR44ZMBITSQMDU/attachment/12/2026.08.10MINFacilityUPSIssue.pdf)。失守防线：双套 UPS 共享第三方区控制输入。见 [FAC-12](./12-facility-ops-human-error.md) 5.3。

### 3.15 【公开事故】NERC 东部互联，2024-07-10：约 1,500 MW 数据中心负荷同时转备用

230 kV 线永久故障加自动重合闸致 82 秒内 6 次故障，约 1,500 MW 数据中心负荷自行转备用，约 1,260 MW 数小时未回网；主因是重合闸撞上扰动计数保护（典型 1 分钟 3 次，未点名运营方）[[15]](https://web.archive.org/web/20251101075708/https://www.nerc.com/pa/rrm/ea/Documents/Incident_Review_Large_Load_Loss.pdf)。失守防线：多站同整定共因动作与人工回网。见 [FAC-20](./20-efficiency-sustainability.md) 5.1、[FAC-19](./19-power-capacity-supply-chain.md) 5.1。

### 3.16 【公开事故】ERCOT 加密矿场，2023-01 至 2025-09：26 次大负载穿越事件

26 次均有矿场间接失负荷超 100 MW；无 UPS 的恒功率电源在跌落时即停，报告另指变频冷却 0.96 p.u. 欠压整定过敏感[[16]](https://web.archive.org/web/20261024001538/https://www.nerc.com/globalassets/our-work/reports/event-reports/incident_review_considering_voltage-sensitive_crypto_load_reductions.pdf)。见 [FAC-19](./19-power-capacity-supply-chain.md) 5.2。

### 3.17 【公开事件·审计报告】Dominion 劳登县，2022 与 2024：通电日期由电网决定

2022 年输电约束暂停新增负载 3 个月，2024 年 7 月告知新增大负载预计延后 12–36 个月（无兆瓦数）；同区多园共享该约束[[17]](https://jlarc.virginia.gov/pdfs/reports/Rpt598.pdf)。见 [FAC-19](./19-power-capacity-supply-chain.md) 5.3。

### 3.18 【公开事故】Dominion 片区电网数据中心，2025 年论文披露：14.7 Hz 极限环振荡

邻线停运叠加 4 台共 267 MW 水电离线后，片区出现约 14.7 Hz（14.6–14.8 Hz）无阻尼振荡近 2 小时，STATCOM 吸收 71 MVAR 压母线电压才平息；根因是站内 UPS 输入级 10–11 Hz 失稳撞限幅形成 14.7 Hz 极限环[[51]](https://doi.org/10.1016/j.segan.2025.101735)[[52]](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)。失守防线：弱电网下 UPS 输入级稳态裕度与围墙内外参数隔离（另一起 AI 站 10 MW、0.4 Hz 强迫振荡见同节）。见 [FAC-17](./17-gpu-rack-power-density.md) 5.1。

### 3.19 【公开事故】ERCOT 330 MW 计算负载，2024-10：23 Hz 次同步振荡与限负荷至 300 MW

后爬至 330 MW 的计算负载于 2024-10-25 因场外通信故障 24 s 掉载约 300 MW；10-28 再超 300 MW 时，20 点/周波录波器测得约 23 Hz、峰峰值约 50 MW 次同步振荡。限载至 300 MW 后振荡消失但三次谐波仍强；根因是旧固件，升级后谐波明显回落但仍未达 IEEE 519[[52]](https://www.esig.energy/wp-content/uploads/2026/03/ESIG-Large-Loads-Disturbance-Events-report-2026.pdf)。失守防线：电力电子固件未入并网核验且低速 PMU 盲区。见 [FAC-17](./17-gpu-rack-power-density.md) 5.2。

## 第 4 章 · 公开事故库（二）：制冷与热失控，火灾、水浸与外部灾害

失冷尺度比供电长一个量级。下图五起（前三起自动热关机，后两起主动下电，含 3.11 电弧引发者）从触发到首批关机历时 47–212 分钟，足够人工处置，但 4.2、4.5、4.8 均卡在 IT 监控外的控制器、复位顺序与水泵上。前 8 节为制冷，后 9 节为火灾、水浸与外部灾害。

![失冷到第一批设备关机，五起事故在 47–212 分钟](assets/21-facility-runbook-index/fig-06.svg)

### 4.1 【公开事故】Facebook Prineville，2011 年夏（2011-11-17 披露）：新风阀全关成内循环

控制逻辑错把新风需求置 0，新风阀全关成闭式回流，蒸发喷淋 100% 满开，冷通道超 26.7 ℃、湿超 95%，多机重启、少量因 PSU 疑似进水滴损坏关机[[18]](https://www.opencompute.org/news/learning-lessons-at-the-prineville-data-center/)。失守防线：缺最小新风下限。见 [FAC-05](./05-air-cooling-airflow.md) 5.1。

### 4.2 【公开事故】AWS 东京 ap-northeast-1，2019-08-23：失效安全与人工排风卡在同一批 PLC

环控主备切换触发第三方缺陷，控制主机与 AHU PLC 均失联，局部既未切最大制冷也无法手动 purge 排风；12:36 超温掉电，15:21 现场复位 PLC 复冷（165 分钟），18:30 恢复多数实例与卷[[19]](https://aws.amazon.com/message/56489/)。失守防线：失效安全与人工旁路共用同一批 PLC。见 [FAC-08](./08-thermal-ride-through.md) 5.2、[FAC-05](./05-air-cooling-airflow.md) 5.2。

### 4.3 【公开事故】Azure East US 2，2022-06-07：UPS 振荡停掉空调

UPS 模块增益偏高引发负载功率振荡，IT 未掉电但 AHU 自保停机待人工复位，市电下复位失败、转柴发才成功；8 个存储扩展单元受损，全程 709 分钟[[20]](https://azure.status.microsoft/en-us/status/history/?trackingId=NMB2-ND0)。失守防线：空调自保与供电侧耦合。见 [FAC-08](./08-thermal-ride-through.md) 5.3。

### 4.4 【公开事故】伦敦热浪，2022-07-19：Google Cloud europe-west2-a 与 Oracle UK South

希思罗达 40.2 ℃。Google 一栋楼多套冗余冷却齐失，212 分钟后主动关机，内部流量初误避全三区，全程 38 h 47 min[[21]](https://status.cloud.google.com/incidents/fmEL9i2fArADKawkZAa2)。Oracle UK South 两台冷机超设计极限失效致部分关机，约 21 h 50 min 结案[[22]](https://ocistatus.oraclecloud.com/api/v2/incidents/ocid1.oraclecloudincident.oc1.phx.amaaaaaavwew44aa7zoskanlspjh4ll6wxhwxrbkbed4d4cnupxexzqzvlyq.json)。失守防线：冷源越过设计气温后冗余同时归零。见 [FAC-06](./06-chillers-heatwave.md) 5.1。

### 4.5 【公开事故】Azure Australia East，2023-08-30：复位路线排错，冷机进水闭锁

雷击暂降后 13 台冷机因群控时序缺陷未自启；现场按相邻顺序复位，64 分钟到末组 5 台时回水过热闭锁；109 分钟起设备热关机，关停两厅余机降温后才重启，末个 SQL Database 环 107 h 19 min 疏散毕[[23]](https://status.azure.com/en-us/status/history/?trackingId=VVTQ-J98)。复盘指按热负载排序可免客损。见 [FAC-06](./06-chillers-heatwave.md) 5.2。

### 4.6 【公开事故】OVHcloud 巴黎 P19，2017-06-29：水冷软管开裂打到风冷存储

水冷塑料软管裂开喷入邻侧临时混放五年的风冷存储柜短路；语音告警当天升级缺陷致首员 11 分钟才到场；阵列抢救失败转备份恢复，历时约 28 h 52 min[[24]](https://blog.ovhcloud.com/fr/posts/web-hosting-a-look-back-at-the-june-29-2017-incident/)。失守防线：异构分房与告警通道。见 [FAC-07](./07-liquid-cooling.md) 5.1。

### 4.7 【公开事故】NCAR Cheyenne，2023-06 与 2023-11：服役末期的水冷系统

6 月冷却故障损两台 InfiniBand 交换机致作业失败率升、更换须全停[[25]](https://arc.ucar.edu/articles/479)；11 月一台 CDU 故障令两柜节点离线[[26]](https://arc.ucar.edu/articles/572)。失守防线：单 CDU 带双柜，退化先现为网络错误。见 [FAC-07](./07-liquid-cooling.md) 5.2。

### 4.8 【公开事故】Google Cloud europe-west4-a，2026-07-15：3 ms 暂降停掉水泵

3 ms 暂降致冷机控制器掉线未启水泵、冷机停运，冗余冷源恰在施工；68 分钟后存储高温关机，大厅达 44 ℃，281 分钟复冷，客户影响 14 h 55 min[[27]](https://status.cloud.google.com/incidents/3BvH3LVGcupoYqV6F4Nw)。失守防线：控制器未接 UPS 且施工期无冗余冷源。见 [FAC-08](./08-thermal-ride-through.md) 5.1。

### 4.9 【公开事故】OVHcloud 斯特拉斯堡 SBG2，2021-03-10：下令断电到能射水用了 92 分钟

能源室起火，00:58 下全站断电令，先后停备电，01:50 远切两路 20 kV 进线，BEA-RI 估 02:30 才具备射水安全条件时 SBG2 已全燃蔓延；无自动灭火且消防水 < 60 m³/h，9 h 27 min 扑灭[[28]](https://www.igedd.developpement-durable.gouv.fr/IMG/pdf/rapport_ovh_67_vdif_cle01cf13.pdf)。失守防线：三路电源快速全断路径。见 [FAC-09](./09-fire-suppression.md) 5.1。

### 4.10 【公开事故】SK C&C 板桥数据中心与 Kakao，2022-10-15：锂电池室起火

B3 电池室起火，气体难压制锂电；电池与部分 UPS 未全隔开致 UPS 停机，防喷水漏电全断电；扑灭约 8.4 h、复电约 85.7 h、Kakao 全恢复约 127.7 h，跨站冗余的 Naver 未断[[29]](https://www.korea.kr/briefing/policyBriefingView.do?newsId=156540855)。失守防线：电池/UPS 分隔与跨楼冗余。见 [FAC-09](./09-fire-suppression.md) 5.2。

### 4.11 【公开事故·媒体报道】ING 布加勒斯特，2016-09-10：放气测试后停了 10 小时

测试 Inergen 气体灭火喷放意外损坏服务器，13:00–23:00 提款机、网银与网站停服；超 130 dB 噪声为媒体报道、ING 未确认[[30]](https://www.bbc.com/news/technology-37337868)。失守防线：放气测试前未迁硬盘负载。见 [FAC-09](./09-fire-suppression.md) 5.3。

### 4.12 【公开事故】Google Compute Engine europe-west1-b，2015-08-13：四次雷击与写缓存

四次雷击致存储短暂失电，部分近写数据位于易受反复放电影响的存储上；约 5% 标准持久盘读写失败，永久丢数 < 0.000001%；状态页 72 h 10 min，零星 I/O 错续至 8 月 17 日[[31]](https://status.cloud.google.com/incident/compute/15056)。失守防线：写缓存反复放电保持力。见 [FAC-10](./10-natural-hazards-siting.md) 5.1。

### 4.13 【公开事故】Azure South Central US，2018-09-04：电压骤升停掉制冷

雷击引发市电高幅值电压骤升，装浪涌抑制器仍停掉机械制冷；47 分钟热缓冲耗尽后存储热关机、部分硬件损坏；因异步异地复制选择原地恢复，约 71 h 11 min 缓解[[32]](https://web.archive.org/web/20180911143420/https://azure.microsoft.com/en-us/status/history/)。失守防线：制冷电压骤升穿越。见 [FAC-10](./10-natural-hazards-siting.md) 5.2。

### 4.14 【公开事故】さくらインターネット石狩，2018-09-06：地震全域停电，柴发控制回路故障

北海道全域停电，柴发启停控制回路故障未自启，3:54 手启时部分 UPS 耗尽，中断 3:08–7:44（4 h 36 min）[[34]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24775)。现场 48 h 重油加补油支撑总计 58 h 57 min 至停机[[33]](https://support.sakura.ad.jp/mainte/mainteentry.php?id=24776)。失守防线：柴发自启回路。见 [FAC-10](./10-natural-hazards-siting.md) 5.3。

### 4.15 【公开事故】Google Cloud europe-west9，2023-04-25：一栋楼进水起火，多个 zone 停机

非 Google 区漏水进 UPS 室起火，消防水尽后紧急全楼断电；该楼同载 europe-west9-a 计算、区域 Spanner 三副本之二及 79% 区域 PD 一副本，Spanner 丢多数派[[35]](https://status.cloud.google.com/incidents/dS9ps52MUnxQfyDGPfkY)。失守防线：单楼持多数派。见 [FAC-11](./11-physical-fault-domains.md) 5.1。

### 4.16 【公开事故】Google Cloud Interconnect 蒙特利尔，2023-08-14：两个域只剩一条光缆

两边缘可用域因前次断纤未修仅剩单物理路径；第三方电缆井起火烧毁租用光缆，zone1 断 8 h 55 min、zone2 断 19 h 11 min[[36]](https://status.cloud.google.com/incidents/ZQFpiLgvHB7a7Ua7o26T)。失守防线：备路修复时限。见 [FAC-11](./11-physical-fault-domains.md) 5.2。

### 4.17 【公开事故】Cloudflare 核心数据中心，2020-04-15：所有外部连接汇于一面配线架

旧设备退役时技术员误拔承载全站外部连接的配线架线缆；控制台与 API 断 261 分钟，边缘网无恙[[37]](https://blog.cloudflare.com/cloudflare-dashboard-and-api-outage-on-april-15-2020/)。失守防线：多运营商汇于单配线架且工单缺禁碰清单。见 [FAC-11](./11-physical-fault-domains.md) 5.3。

## 第 5 章 · 公开事故库（三）：硬件批次、固件与维修完整链路

硬件缺陷常潜伏于常态统计之外，在检修、到点或重启时集中暴露（下图跨度从 2 天至 4 年余）。末节单列全书 24 个【示意】场景，不与公开案例混排。

![潜伏缺陷在检修、到点或重启那一刻才暴露](assets/21-facility-runbook-index/fig-07.svg)

### 5.1 【公开事故】Backblaze Seagate ST3000DM001，2012–2015：同一型号的年失效率到 47.2%

2012-01 起部署 4,829 块 3TB 盘，至 2015-03-31 坏 1,423 块（29.5%）；逐年失效率 2.7%、5.4%、47.2%（原因仅推测）[[38]](https://www.backblaze.com/blog/3tb-hard-drive-failure/)。失守防线：同型号同批独立假设。见 [FAC-13](./13-hardware-failure-rates.md) 5.1。

### 5.2 【厂商公告】HPE SAS SSD，2019-11 与 2020-03：通电满 32,768 / 40,000 小时失效

2019-11 公告：早于 HPD8 固件部分型号满 32,768 h（3 年 270 天 8 h）不可恢复失效[[39]](https://support.hpe.com/hpesc/public/docDisplay?docId=emr_na-a00092491en_us)；2020-03 公告：早于 HPD7 另批型号满 40,000 h（4 年 206 天 16 h）失效[[40]](https://support.hpe.com/hpesc/public/docDisplay?docId=a00097382en_us)。属预防公告，对应固件与通电小时盘点。见 [FAC-13](./13-hardware-failure-rates.md) 5.2。

### 5.3 【公开事故】Meta 查询基础设施，2021 年论文披露：一个核把 Int(1.1^53) 算成 0

Spark 流水线文件经幂函数得 0 致数据库随机缺文件，监控无异常，缩至单核在第 59 号核复现 `Int(1.1^53)` 得 0 并筛出机群同类机[[41]](https://arxiv.org/abs/2102.11245)。失守防线：仅入场筛查未贯全寿命。见 [FAC-14](./14-burn-in-acceptance.md) 5.1。

### 5.4 【公开事故】Hacker News，2022-07-08：主备 SSD 相隔约 7 小时失效

主备机分处不同机柜电路，先后约 23:00、06:00（太平洋时间）相隔约 7 h 宕机[[42]](https://news.ycombinator.com/item?id=32030400)，停服 7 h 45 min[[43]](https://news.ycombinator.com/item?id=32026571)。托管商估通电 39,984–40,032 h，40,000 h 固件缺陷为运营方认同、未经厂商确认假说（出自讨论串）。见 [FAC-14](./14-burn-in-acceptance.md) 5.2。

### 5.5 【公开事故】Wikimedia Cloud VPS，2019-02-10 至 02-14：RAID 告警 3 天无人处理

首台宿主机 RAID 工单 3 天无人认领，次台重启失败致 64 台虚机失联后团队才知情（距首警 3 天 3 h 13 min），排空因需 3 人一天被推迟[[44]](https://wikitech.wikimedia.org/wiki/Incidents/2019-02-13_cloudvps)。失守防线：工单认领时限与 24 h 换件协议余量。见 [FAC-15](./15-repair-rma-spares.md) 5.1。

### 5.6 【公开事故】Wikimedia labstore1001，2014-11-06：磁盘柜没有备件

主存储失见两磁盘柜，逐件排查定位线缆，宕机 3 h 04 min；现场缺磁盘柜备件，事后增购[[45]](https://wikitech.wikimedia.org/wiki/Incidents/20141106-Labstore)。失守防线：按 FRU 种类的备件覆盖。见 [FAC-15](./15-repair-rma-spares.md) 5.2。

### 5.7 【公开事故】Wikimedia parsercache pc1008，2020-03-16：检查全绿的性能退化

错数全 0、控制器正常，但 fio 随机读仅同批 58.0%[[46]](https://phabricator.wikimedia.org/T247787)；换预购备机后恢复，降级 18:00–19:24（84 分钟）[[47]](https://wikitech.wikimedia.org/wiki/Incidents/2020-03-19_parsercache)。无日志难走 RMA，重建 RAID 重装恢复。失守防线：仅凭计数器判障，缺同型号横向基准。见 [FAC-15](./15-repair-rma-spares.md) 5.3。

### 5.8 【公开事故】GitHub，2016-01-28：同一硬件类别的服务器重启后认不到盘

主站短暂供电扰动致逾 25% 服务器重启，同硬件类因已知固件缺陷认不到盘，跨柜分布的多个 Redis 集群齐离线 2 h 06 min[[48]](https://github.blog/news-insights/the-library/january-28th-incident-report/)。失守防线：冗余组内固件与硬件同质化。见 [FAC-16](./16-firmware-bmc-fleet.md) 5.1。

### 5.9 【厂商公告】Spectre 变种 2 微码，2018-01：发布、叫停与回退

Red Hat 1 月 16 日因不稳定将微码回退至 1 月 3 日前版本[[49]](https://access.redhat.com/errata/RHSA-2018:0093)；1 月 22 日 Intel 叫停，Microsoft 提供仅关 CVE-2017-5715 缓解的带外更新[[50]](https://support.microsoft.com/help/4078130)。失守防线：发布前浸泡；生效的是预置回退路径。见 [FAC-16](./16-firmware-bmc-fleet.md) 5.2。

### 5.10 【公开事故】橡树岭 Titan 超算，2015–2018：板载电阻硫化银腐蚀更换 58.9% GPU

返工批 K20X 板载贴片电阻硫化银（$`\mathrm{Ag_2S}`$）腐蚀，全机 GPU MTBF 从 `2015-Q4` 前 > 33 h 跌至 `2016-Q4` 的 2.7 h（单季 813 次），滚动换卡约 11,000 张（占 18,688 张 58.9%），顶层高温加速老批次失效[[53]](https://www.osti.gov/biblio/1771896)。见 [FAC-18](./18-gpu-fleet-hardware-failures.md) 5.1。

### 5.11 【公开事故】Imbue 4,088 卡 H100 集群，2024 年披露：开荒期停机、PCIe 降宽与缺盲板热回流

511 台 8 卡机点亮时约 10% 无法启动，能启者约 1/4 因线束松脱降宽至 `x4 < x16`，网络柜缺盲板致光模块空载超 70 ℃、首测涌约 1,800 条误码告警[[54]](https://imbue.com/research/70b-infrastructure/)。失守防线：盲板核查、PCIe 宽度校验与满线速烤机。见 [FAC-18](./18-gpu-fleet-hardware-failures.md) 5.2。

### 5.12 【示意】全书 24 个示意场景

以下 24 节为按机制构造的无具名算例，可直接作演练初稿。FAC-07 第 5.3 节已改标【公开事件·审计报告】（出自 OCP 白皮书与 Frontier 论文），不入本表也不计入前 47 起。

| 篇·节 | 场景 | 机制 |
|---|---|---|
| [FAC-01](./01-power-chain.md) 5.4 | A 路计划停电，双电源机成批掉电 | PSU 告警降级、接线错、休眠 PSU 致超额 |
| [FAC-02](./02-ups-generator.md) 5.5 | 雷雨夜两度闪断，次次柴发未接上 | 电池未满，柴发处人工复位闭锁 |
| [FAC-03](./03-rack-power-budget.md) 5.4 | B 路检修，A 路单相过载 | 总功率告警掩盖相不平衡 |
| [FAC-04](./04-tier-availability-math.md) 5.3 | 「2N 99.9999%」报告三处漏算 | 共因 β、单路检修暴露、单路径冷源串联 |
| [FAC-05](./05-air-cooling-airflow.md) 5.4 | A2 混插 H1 且漏盲板 | 热回流抬高进风触降频 |
| [FAC-06](./06-chillers-heatwave.md) 5.3 | 市政断水叠排污阀卡开 | 备水提前见底，冷凝器结垢 |
| [FAC-07](./07-liquid-cooling.md) 5.4 | 快插半锁紧叠滤芯脏堵 | 单托盘流量跌落秒级降频 |
| [FAC-08](./08-thermal-ride-through.md) 5.4 | 训存混合机房失冷 | 无序热保对照自动分级卸载 |
| [FAC-09](./09-fire-suppression.md) 5.4 | BBU 柜热失控遇气体灭火 | 保持期后可燃气积聚 |
| [FAC-10](./10-natural-hazards-siting.md) 5.4 | 河边园区地下油泵 | 排水泵仅市电，输油泵进水 |
| [FAC-11](./11-physical-fault-domains.md) 5.4 | 两自建区共用上级变电站 | 共因暂降，仲裁与主库同侧 |
| [FAC-12](./12-facility-ops-human-error.md) 5.4 | 跨班维护复电落凌晨 | 交接缺步号，夜间失误率升 |
| [FAC-13](./13-hardware-failure-rates.md) 5.3 | 小样本新型号看板 | AFR 点估计缺置信区间 |
| [FAC-14](./14-burn-in-acceptance.md) 5.3 | GPU 节点上架验收 | r1 全过，r3 与 all-reduce 各拦一台 |
| [FAC-15](./15-repair-rma-spares.md) 5.4 | 均值备件池遇批次失效 | 76 块备件 2.6 天耗尽 |
| [FAC-16](./16-firmware-bmc-fleet.md) 5.3 | BMC 认证绕过补丁战役 | 漏 16.7% 机器且暂存未激活 |
| [FAC-17](./17-gpu-rack-power-density.md) 5.3 | 8 柜摆动令 1,250 A 母线脱扣 | 15 min 均值合格，RMS 铜耗 1.25 倍 |
| [FAC-17](./17-gpu-rack-power-density.md) 5.4 | 转柴发检查点恢复 +3.6 MW 阶跃 | 阶跃超调速器红线致低频解列 |
| [FAC-18](./18-gpu-fleet-hardware-failures.md) 5.3 | 48 备机分摊 16 轨优化段 | 联合满配率 6.1%，18 备机跨段不可借 |
| [FAC-18](./18-gpu-fleet-hardware-failures.md) 5.4 | 未烤机返修卡叠 8 行重映射耗尽 | 首日失效率 14.22 倍，第 9 错硬锁死 |
| [FAC-19](./19-power-capacity-supply-chain.md) 5.4 | 变压器晚到一年 | 推迟一年后 30 MW 无容量 |
| [FAC-20](./20-efficiency-sustainability.md) 5.2 | 雷雨季开 ECO 模式 | STS 翻转叠跌落致单电源交换机重启 |
| [FAC-20](./20-efficiency-sustainability.md) 5.3 | 需求响应撞跨区切流 | 窗口内仍缺 4 MW |
| [FAC-20](./20-efficiency-sustainability.md) 5.4 | 提温后冷机跳机 | 各级降载阈值提前触发 |

## 第 6 章 · 共同放大器与演练题

47 起公开案例触发点常极小（3 ms 暂降、160 A 整定值、一面配线架），将其放大成大面积停机的，是五种反复出现的结构。

### 6.1 五种放大器

1. **冗余共享单一故障件**：europe-west2-b 共用传感器（3.4）、Cologix 共享 EPO（3.14）、europe-west9 单楼持两副本（4.15）、蒙特利尔单光缆（4.16）、Cloudflare 单配线架（4.17）。对应 [FAC-11](./11-physical-fault-domains.md) 第 6、9 项与 [FAC-12](./12-facility-ops-human-error.md) 第 11 项。
2. **控制回路与 PLC 单点**：AWS EU West 并机 PLC（3.2）、Azure West US 转换控制（3.5）、AWS 东京 AHU PLC（4.2）、Azure Australia East 群控时序（4.5）、europe-west4-a 冷机控制器（4.8）。对应 [FAC-02](./02-ups-generator.md) 第 8 项与 [FAC-08](./08-thermal-ride-through.md) 第 1 项。
3. **检修窗口单路运行**：europe-west2-b 1N 维护（3.4）、eqsin B 路检修（3.8）、Azure West Europe（3.12）、GCE us-central1-f（3.13）、europe-west4-a 施工缺冗余冷源（4.8）。对应 [FAC-12](./12-facility-ops-human-error.md) 第 1–4 项。
4. **潜伏到点的批次与固件缺陷**：HPE 通电小时（5.2）、Hacker News 主备隔 7 h 失效（5.4）、Backblaze 47.2%（5.1）、GitHub 同类机认不到盘（5.8）、Titan 电阻腐蚀（5.10）。对应 [FAC-13](./13-hardware-failure-rates.md) 第 12 项、[FAC-14](./14-burn-in-acceptance.md) 第 1、10 项与 [FAC-18](./18-gpu-fleet-hardware-failures.md) 第 9 项。
5. **恢复期再放电与上电冲击**：AWS us-east-1 隔 33 min 两次失电（3.1）、GCE 2015 反复放电丢缓存（4.12）、NERC 约 1,260 MW 久未回网（3.15）、Azure West US 状态不一致慢送电（3.5）、PDX-04 合闸坏断路器超备件（3.3）。对应 [FAC-10](./10-natural-hazards-siting.md) 第 7 项、[FAC-20](./20-efficiency-sustainability.md) 第 10 项与 [FAC-08](./08-thermal-ride-through.md) 第 12 项。

![47 起公开案例收拢成五种放大器](assets/21-facility-runbook-index/fig-08.svg)

五种放大器常态下均不可见：共享件在单线图上画作两路，单点藏在「主备」字面后，潜伏缺陷不入 AFR，恢复风险发生在事故看似结束后。因此上线前 98 项与年审 83 项比告警中 44 项更能阻断此类事故。

### 6.2 把公开事故改成演练题

演练从放大器出发，用清单项验收，最终产出对清单的修订：

![把公开事故改成演练题：从放大器出发，用清单项验收](assets/21-facility-runbook-index/fig-09.svg)

1. **选案例**：从第 3–5 章挑同构事故，标明放大器编号与失守防线（如 3.13 GCE us-central1-f，放大器 3，窗前未读电源模块状态）。
2. **找同构点**：按对应清单列出本环境对象（如 FAC-01 第 4 项盘点全部双电源 PSU 状态）。
3. **写可证伪假设与中止线**：「断一侧 60 秒内报冗余丢失，复电后自动回 `OK`」，业务指标越门限即中止回切。
4. **最小范围注入**：在检修窗口内选单台非关键机、单插座限时执行。
5. **验收并回填清单**：将复现的隐患写回判据（如 FAC-12 第 2 项从管理接口读状态而非仅看指示灯）。

```bash
# drill sketch for case 3.13: one dual-PSU server, A-side outlet off for 10 minutes
ipmitool sdr type "Power Supply"     # before: both supplies report ok
# switch off the A-side outlet on the rack PDU, wait 60 s
ipmitool sdr type "Power Supply"     # expect: one supply reports input lost, an alert reaches on-call
# switch the outlet back on, wait 60 s
ipmitool sdr type "Power Supply"     # pass only if the supply returns to ok without manual action
```

10 分钟与 60 秒为本篇建议值。复电后仍报禁用或缺失，即复现了 GCE 2016 隐患。演练方法见 [SRE-RunBook 混沌演练篇](https://zyaochen.github.io/sre-runbook/16-chaos-drills/)。

## 第 7 章 · Runbook：设施值班、检修窗口和年度评审怎样用这些清单

以下 12 项按值班、开窗与年审排列，未标出处者为本篇建议值。

- [ ] **告警通知带清单入口**：供电、温度与硬件告警模板附第 2 章对应条目与首条命令；月抽 10 条，缺入口超 1 条即补模板。
- [ ] **首条命令季检跑通**：每季度在各类设备上实跑第 2 章首条命令，如 `ipmitool sdr type "Power Supply"`、`upsc <ups>@<host>`、`smartctl -A /dev/sdX` 等。报错或读不到判据字段的命令数大于 0 时，换成本环境等价命令并更新清单。
- [ ] **失冷入口计时**：每季演练进风告警至执行 FAC-08 第 7 项（T1 切流与封顶）；耗时超 FAC-20 第 4 项重算至 32 ℃ 分钟数时改自动触发。
- [ ] **冷机故障码分流**：演练读 `bacrp <id> 3 94 85` 等三类故障位，跳机至定类超 2 分钟（FAC-06 第 9 项）即修点位映射与手册。
- [ ] **非常规运行方式通知**：进单路、转柴发或 UPS 旁路须 15 分钟内通知使用方（FAC-01 第 11 项）；月核 `snmpget -v2c -c $COMMUNITY $UPS UPS-MIB::upsOutputSource.0` 与通知记录，不一致 > 0 即追查。
- [ ] **开窗前调取 29 项**：按第 1.3 节「检修窗口前」执行 FAC-12（1–10）、FAC-01（2、4、12）、FAC-04（10–11）与 FAC-17（3），任一不通过不开窗。
- [ ] **放回流量前告警清零**：检修收尾 BMS、DCIM 与网管未清告警为 0 或逐条书面解释（FAC-12 第 3 项，对照 3.8 eqsin）。
- [ ] **检修中的控制输入**：开窗前列全可停在役 UPS、柴发、冷机的控制输入（EPO、火警联动、群控、PLC），位于第三方区数 > 0 则确认窗内暂停作业（FAC-12 第 11 项，对照 3.14）。
- [ ] **共享件年度盘点**：每年盘点每对「独立」故障域共享的楼、变电站、冷源、光缆汇合点与控制回路，共享数 > 0 写入容灾文档并按 FAC-11 第 4.1 节以 β 复算。
- [ ] **到点类缺陷预警**：每月汇总 `smartctl -A /dev/sdX` 与 `nvme smart-log /dev/nvmeX` 通电小时，对照公告阈值（如 32,768、40,000 h），余不足 90 天盘数 > 0 即排升级或替换（FAC-13 第 12 项）。
- [ ] **事故库季度演练**：每季从第 3–5 章选 1 起按第 6.2 节五步演练；报告列放大器编号、清单项与结果，无清单修订记未完成。
- [ ] **年度复审清单与归档新事故**：每年重跑 1.1 节盘点与 `calc/21.py`；新事故 10 个工作日内按第 3–5 章格式归档并补缺项；告警中条目占比 < 15%（本篇 44 / 254 = 17.3%）时检查遗漏动作。

## 延伸阅读

- [FAC-00｜索引｜SRE-Facility：地图、篇目与阅读路径](./README.md)：全书四维与阅读路径。
- [FAC-22｜索引｜设施工程算术速查：七组公式、适用条件与复算脚本](./22-facility-arithmetic.md)：第 2 章跳过算术项的 `tools/arith.py` 汇总。
- [FAC-12｜灾害与故障域｜设施运维与人为失误](./12-facility-ops-human-error.md)：放大器 3 完整机制。
- [NET-21｜索引｜网络排障 Runbook 总表与公开网络事故案例库](https://zyaochen.github.io/sre-network/21-runbook-outage-index/)：网络层同类索引。
- [SRE-RunBook 第 3 篇：故障域](https://zyaochen.github.io/sre-runbook/03-failure-domains/)、[第 16 篇：混沌演练](https://zyaochen.github.io/sre-runbook/16-chaos-drills/)、[第 27 篇：Runbook 索引](https://zyaochen.github.io/sre-runbook/27-runbook-index/)：相关故障、演练与清单方法。
- [CTL-17 功率封顶控制](https://zyaochen.github.io/sre-control/17-power-capping-control/)：FAC-08 第 7 项功率封顶控制侧。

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
