# FAC-22｜索引｜设施工程算术速查：七组公式、适用条件与复算脚本

> 本篇将全书前 20 篇正文用到的设施算式收拢为七组、33 个 `tools/arith.py` 子命令。每条公式均给出出处、成立前提、正文失效案例与一行可复跑的终端命令。
>
> 设施算式多建立在负载均衡、故障独立与工况恒定等假设之上，评审时先核对前提再套用结果。文中公开资料核对于 2026 年 12 月。

## 核心结论

- **冗余上限由共因决定**：单路年停机 472.9 分钟时，两路独立并联为 0.43 分钟；按 NUREG/CR-5485 β 因子模型[[1]](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)，β = 5% 时 2N 为 24.03 分钟，加第三路（三取一）也只降到 23.65 分钟，增益停在 $`1/\beta`$ 附近。
- **负载率按失一路后核定**：$`k`$ 套系统均分负载，失一套后幸存者升至常态 $`k/(k-1)`$ 倍；同式用于 5+1 冷机组，40 ℃ 时六台全开 81.4%，跳一台达 97.7%。
- **风量与流量线性、风机功耗三次方**：旁通占比 $`\beta`$ 时送风放大 $`1/(1-\beta)`$ 倍，风机功耗放大其三次方[[2]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)；液冷 80 kW 在 10 ℃ 温差需 115.8 L/min 纯水，15 ℃ 降至 77.2 L/min。
- **热容定失冷窗口量级**：同为 $`P/C`$，百柜大厅 10 kW/柜为 2.19 ℃/min[[3]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)，700 W 加速卡冷板断流为 4.52 ℃/s。
- **小样本故障率只看区间**：1 万盘日坏 1 块，AFR 点估计 3.65%，95% 区间 0.09%–20.34%[[4]](https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm)；按均值备件近半周期会缺货。

全书四维对应关系：第 1–2 章电力连续性，第 3–4 章热余量，第 5 章物理故障域，第 6 章硬件可靠性，第 7 章跨电力与热两维。

![七组 33 个子命令，每组回答一类设施问题](assets/22-facility-arithmetic/fig-01.svg)

| 章 | 公式组 | 子命令 | 解决的问题 | 对应篇 |
|---|---|---|---|---|
| 1 | 供电冗余与可用性 | `nplus` `afterloss` `chain` `series` `parallel` `downtime` `betakoon` | 单路负载、失一路余量、冗余停机分钟 | [FAC-01](./01-power-chain.md)、[04](./04-tier-availability-math.md) |
| 2 | UPS、柴发与配电 | `relay` `gensets` `battlife` `kva3` `neutral` `rms` | 接力时长、柴发台数、回路 kVA、摆动铜耗 | [FAC-02](./02-ups-generator.md)、[03](./03-rack-power-budget.md)、[17](./17-gpu-rack-power-density.md) |
| 3 | 风冷 | `airflow` `bypass` `fan` | 机柜风量、漏风与提温代价 | [FAC-05](./05-air-cooling-airflow.md) |
| 4 | 液冷与失冷 | `liquid` `hammer` `rise` `tes` | 流量、水锤冲击、失冷窗口 | [FAC-07](./07-liquid-cooling.md)、[08](./08-thermal-ride-through.md) |
| 5 | 灾害与故障域 | `returnperiod` `rtt` `maxdist` `commoncause` | 寿命期遇灾、站点距、共因停机 | [FAC-10](./10-natural-hazards-siting.md)、[11](./11-physical-fault-domains.md) |
| 6 | 硬件机群 | `afr` `mtbf` `arrhenius` `sample` `spares` `jobmtbf` `segspares` | AFR 区间、加速、备件、万卡 MTBF | [FAC-13](./13-hardware-failure-rates.md)–[15](./15-repair-rma-spares.md)、[18](./18-gpu-fleet-hardware-failures.md) |
| 7 | 容量与能效 | `trigger` `wue` | 扩容立项时点、源头水耗 | [FAC-19](./19-power-capacity-supply-chain.md)、[20](./20-efficiency-sustainability.md) |

## 第 1 章 · 供电冗余与可用性：独立假设决定了冗余值多少分钟

供电冗余式子只有乘除，难点在于默认前提：负载均分、故障独立、切换成功。

### 1.1 N+1 并联的模块负载上限（`nplus`）

$$\rho_{\max} = \frac{N}{N+r}$$

出处：Schneider WP 75 并联冗余定义与 240 kW 模块表[[5]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)；见 [FAC-01](./01-power-chain.md) 2.2、[FAC-04](./04-tier-availability-math.md) 3.2（叠加 90% 红线）。

前提：同容量模块共母线均分负载，坏一台后余 $`N`$ 台瞬时接管。块冗余（catcher）须按能否接住最大块核对；并联母线为单点；检修切出一台时 $`r=0`$，FAC-04 的 4 × 500 kW 检修中再坏一台即达 135.0%。

```text
$ python3 tools/arith.py nplus 1 1
max load per module 50.0%
$ python3 tools/arith.py nplus 2 1
max load per module 66.7%
$ python3 tools/arith.py nplus 3 1
max load per module 75.0%
$ python3 tools/arith.py nplus 4 1
max load per module 80.0%
$ python3 tools/arith.py nplus 3 2
max load per module 60.0%
```

前四行对应 WP 75 的 2 × 240 至 5 × 60 kW；N = 3 为 75.0%，乘 90% 红线得 FAC-04 的 67.5%。

### 1.2 失去一套后的幸存者负载（`afterloss`）

$$\rho_{\text{after}} = \rho \cdot \frac{k}{k-1}$$

出处：WP 75 2N 与分布式冗余推导[[5]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)；见 FAC-01 2.3–2.4、4.1，[FAC-06](./06-chillers-heatwave.md) 3.2 将同式用于 5+1 冷机组（YORK YCAL 降额曲线）。

前提：失载均分至幸存者，接线不均则单路更高。用于冷机时 $`\rho`$ 取该环温降额冷量（35 ℃ 选型机组在 45 ℃ 仅剩 877.2 kW）。FAC-03 5.1 的 Monnit 事故中，备用路同位断路器随即过载跳闸。

```text
$ python3 tools/arith.py afterloss 0.6 2
load after one loss 120.0%
$ python3 tools/arith.py afterloss 0.667 3
load after one loss 100.1%
$ python3 tools/arith.py afterloss 0.7 3
load after one loss 105.0%
$ python3 tools/arith.py afterloss 0.767 6
load after one loss 92.0%
$ python3 tools/arith.py afterloss 0.814 6
load after one loss 97.7%
$ python3 tools/arith.py afterloss 0.874 6
load after one loss 104.9%
```

0.667 输出 100.1% 系舍入；后三行对应 FAC-06 冷机在 35/40/45 ℃ 的常态与跳一台负载（45 ℃ 时 87.4% → 104.9%，N+1 归零）。

### 1.3 效率链（`chain`）

$$\eta_{\text{chain}} = \prod_i \eta_i, \qquad P_{\text{in}} = \frac{P_{\text{out}}}{\eta_{\text{chain}}}$$

出处：LBNL 2008 典型交流链[[6]](https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf)与 Barroso 等 2019 四级功率链[[7]](https://doi.org/10.1007/978-3-031-01761-2_4)；见 FAC-01 4.2。

前提：各级效率绑定负载率（冗余 UPS 常在 25%–80%，双路 PSU 约 25%）。LBNL 三级不含板上 VR，Barroso 四级含 VR，不可直比。

```text
$ python3 tools/arith.py chain 0.85 0.98 0.73
overall efficiency 60.81%
$ python3 tools/arith.py chain 0.97 0.97 0.94 0.96
overall efficiency 84.91%
$ python3 tools/arith.py chain 0.99 0.97 0.94 0.96
overall efficiency 86.66%
```

84.91% 链送 1,000 kW 需取 1,178 kW；第三行 ECO 99% 代价见 [FAC-20](./20-efficiency-sustainability.md) 4.2。

### 1.4 串联可用性（`series`）

$$A_{\text{series}} = \prod_i A_i, \qquad U_{\text{series}} \approx \sum_i U_i$$

出处：IEEE 3006.7-2013[[8]](https://standards.ieee.org/ieee/3006.7/4446/)；见 FAC-01 4.3、FAC-04 4.1 与 4.3。

前提：环节独立、维修时间已计入。FAC-04 5.2 的 europe-west3-c 事故中，单台 PDU 电弧同时伤及供电与制冷。

```text
$ python3 tools/arith.py series 0.9999 0.9995 0.9999 0.9998
availability 0.999100 (7.88 h, 472.9 min per year)
$ python3 tools/arith.py series 0.9999992 0.99995
availability 0.999949 (0.45 h, 26.7 min per year)
$ python3 tools/arith.py series 0.99995428 0.9995
availability 0.999454 (4.78 h, 286.8 min per year)
```

三行依次为 FAC-01 单路（472.9 min）、独立 2N 串共用开关柜（26.7 min）、FAC-04 整站 β = 5% 供电串单路径冷冻水干管（286.8 min，制冷占九成以上）。

### 1.5 并联可用性（`parallel`）

$$A_{\text{parallel}} = 1 - \prod_i (1 - A_i)$$

出处：同 1.4 节[[8]](https://standards.ieee.org/ieee/3006.7/4446/)；见 FAC-01 4.3。

前提：路径完全独立且切换必成。AWS 2012（柴发未稳压）与 Cloudflare PDX-04（接地保护同断双市电与柴发）说明此结果仅作下限。

```text
$ python3 tools/arith.py parallel 0.9991002 0.9991002
availability 0.99999919 (0.43 min per year)
```

FAC-04 5.3 将 0.43 min 写成「六个九」，补回共因、检修与制冷后为 286.82 min。

### 1.6 可用性换算停机时长（`downtime`）

$$D = (1 - A) \times 8760\ \text{h}$$

出处：Uptime 白皮书 TUI3026F 表 2[[9]](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)；见 FAC-04 2.1–2.2。

前提：年均时间口径。Tier 百分比源于 16 座机房统计（每次计 4 h IT 恢复），非预测；服务恢复更长（AWS 悉尼 81 min 复电、575 min 实例恢复）。

```text
$ python3 tools/arith.py downtime 0.99671
28.82 h = 1729.2 min per year
$ python3 tools/arith.py downtime 0.99995
0.44 h = 26.3 min per year
$ python3 tools/arith.py downtime 0.999
8.76 h = 525.6 min per year
```

Tier I 反推 28.82 h（统计 28.8 h），Tier IV 传值 26.3 min；末行为 FAC-11 示意 $`u = 0.1\%`$。

### 1.7 β 因子下的 k-of-n 不可用度（`betakoon`）

$$q_1 = (1-\beta)\,q, \qquad U = \sum_{m=n-k+1}^{n} \binom{n}{m} q_1^{m}(1-q_1)^{n-m} + \beta q$$

出处：NUREG/CR-5485 附录 A[[1]](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)，IEC 61508-6 经验范围（PLC 0.005–0.05，现场设备 0.01–0.1）[[10]](https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems)；见 FAC-04 4.1、[FAC-11](./11-physical-fault-domains.md) 4.2。

前提：通道 $`q`$ 同、共因致全组齐失。$`q \sim 10^{-3}`$ 且 $`\beta \ge 1\%`$ 时增益趋近 $`1/\beta`$。europe-west2 主备 PLC 同逻辑共传感器即 β 趋近 1 之例。

```text
$ python3 tools/arith.py betakoon 8.9975e-4 0 1 2
group unavailability 8.096e-07 (0.43 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.01 1 2
group unavailability 9.791e-06 (5.15 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.05 1 2
group unavailability 4.572e-05 (24.03 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.05 2 3
group unavailability 4.718e-05 (24.80 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.05 1 3
group unavailability 4.499e-05 (23.65 min per year)
$ python3 tools/arith.py betakoon 8.9975e-4 0.1 1 2
group unavailability 9.063e-05 (47.64 min per year)
$ python3 tools/arith.py betakoon 0.001 0 2 3
group unavailability 2.998e-06 (1.58 min per year)
$ python3 tools/arith.py betakoon 0.001 0.01 2 3
group unavailability 1.294e-05 (6.80 min per year)
```

参数序为 $`q`$、β、$`k`$、$`n`$。β = 5% 时二取一、三取二、三取一仅差 24.03/24.80/23.65 min；10% 非错开测试筛查值为 47.64 min；末两行对应 FAC-11 三楼多数派（1.58 → 6.80 min）。

![2N 的年停机由共因和共用件决定](assets/22-facility-arithmetic/fig-02.svg)

## 第 2 章 · UPS、柴发与配电：铭牌数字要先换算成可以长期用的那一部分

下面把铭牌值折算为现场值：电池按温折寿、柴发按额定折出力、断路器按持续负载与环温折电流。

### 2.1 失电到柴发满载的接力时间（`relay`）

$$T_{\text{relay}} = t_{\text{detect}} + t_{\text{start}} + t_{\text{sync}} + n_{\text{step}} \cdot t_{\text{step}}$$

出处：Rehlko 对 NFPA 110 解读（1–3 s 确认、Type 10 启动）[[11]](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)，Cummins 瞬态白皮书（G2/G3 恢复 3–6 s）[[12]](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)；见 [FAC-02](./02-ups-generator.md) 3.1–3.2、4.2。

前提：串行一次成功无重试，仅估正常自动序列。europe-west2（FAC-02 5.1）PLC 未启序列，7 分钟后掉电。

```text
$ python3 tools/arith.py relay 3 10 5 4 5
38 s from utility loss to full load
$ python3 tools/arith.py relay 3 10 5 0 0
18 s from utility loss to full load
```

自动接力 38 s 仅占 5 min（300 s）电池的 12.7%；直投省 20 s 但须扛整站阶跃。FAC-02 四份复盘里失电到掉电仅 4–7 min（240–420 s）。

![自动接力 38 秒，人工处置的窗口只有几分钟](assets/22-facility-arithmetic/fig-03.svg)

### 2.2 柴发台数与额定类型（`gensets`）

$$N = \left\lceil \frac{P_{\text{site}}}{P_{\text{unit}} \cdot f} \right\rceil, \qquad N_{\text{install}} = N + r$$

出处：Uptime Topology 2.5、3.3 节引用 ISO 8528-1 三种额定[[13]](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)；见 FAC-02 3.4、4.4。

前提：$`f`$ 为无限时长出力比（持续 1.0、基本 0.7，备用无认证不计入），不含海拔与环温降额。台数挡不住共用保护（PDX-04 10 台同停）。

```text
$ python3 tools/arith.py gensets 10000 1600 1.0
N = 7, install 8
$ python3 tools/arith.py gensets 10000 1600 0.7
N = 9, install 10
$ python3 tools/arith.py gensets 10000 1600 0.7 2
N = 9, install 11
```

10 MW 配 1,600 kW 机组：持续 7+1 台、基本 9+1 台，差 2 台；$`f`$ 取错常在数十小时停电时暴露。

### 2.3 电池寿命的温度折减（`battlife`）

$$L' = L \cdot 0.5^{\Delta T / h}$$

出处：Schneider WP 229（VRLA 与锂电每升 8–10 ℃ 寿命减半）[[14]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)；见 FAC-02 2.3。

前提：$`\Delta T`$ 为年均环温高于 25 ℃ 之差，$`h \in \{8, 10\}`$，不盖单体故障与循环。Azure South Central US（FAC-02 5.3）转柴发途中单厅电池故障超出此规则。

```text
$ python3 tools/arith.py battlife 4 10 8
life 1.7 years
$ python3 tools/arith.py battlife 4 10 10
life 2.0 years
$ python3 tools/arith.py battlife 12 10 8
life 5.0 years
$ python3 tools/arith.py battlife 12 10 10
life 6.0 years
```

35 ℃ 下 4 年 VRLA 剩 1.7–2.0 年，12 年锂电剩 5.0–6.0 年。

### 2.4 三相回路容量（`kva3`）

$$S_{3\phi} = \sqrt{3}\, V_{LL}\, I, \qquad S_{\text{cont}} = S_{3\phi} \cdot f$$

出处：Legrand《iPDU Handbook》[[15]](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)，NEC 210.20(A) 80% 规则[[16]](https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/)，ABB MCB 温度降额目录[[17]](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)；见 [FAC-03](./03-rack-power-budget.md) 1.1、2.1–2.2。

前提：$`V_{LL}`$ 为线电压、PF=1；$`f=0.8`$ 用于北美，IEC 取 1 再按环温折减（ABB S200 32 A 在 50 ℃ 为 30.1 A）。默认三相平衡；FAC-03 5.4 总负载 74.4% 时 L1 已达 32.5 A（101.5%）。

```text
$ python3 tools/arith.py kva3 415 30 0.8
21.6 kVA at rating, 17.3 kVA continuous
$ python3 tools/arith.py kva3 400 32 1
22.2 kVA at rating, 22.2 kVA continuous
$ python3 tools/arith.py kva3 208 30 0.8
10.8 kVA at rating, 8.6 kVA continuous
$ python3 tools/arith.py kva3 230 32 1
12.7 kVA at rating, 12.7 kVA continuous
```

保留一位小数（对应 FAC-03 的 21.56、17.25、22.17 kVA）。末行演示误把 230 V 相电压作线电压少算 $`\sqrt{3}`$ 倍。

### 2.5 wye 接法的中性线电流（`neutral`）

$$I_N = \left| I_a + I_b \angle{-120^\circ} + I_c \angle{120^\circ} \right|$$

出处：FAC-03 1.4 推导；Schneider WP 26 给出符合 IEC 谐波标准时中性线理论上界 1.7 倍相电流[[18]](https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN)。

前提：四线 wye、线性负载、PF=1；非线性三次谐波在中性线叠加，带 PFC 电源已使其不再占主导。失相案例见 FAC-03 5.3 Wikimedia eqiad。

```text
$ python3 tools/arith.py neutral 24 24 24
neutral 0.0 A
$ python3 tools/arith.py neutral 24 16 8
neutral 13.9 A
$ python3 tools/arith.py neutral 0 24 24
neutral 24.0 A
$ python3 tools/arith.py neutral 32.5 21.7 17.3
neutral 13.5 A
```

平衡为 0、失一相为 24.0 A；末行为 FAC-03 5.4 B 路检修时 A 侧中性线 13.5 A。

### 2.6 周期阶跃负载的有效值与铜耗放大（`rms`）

$$P_{\text{mean}} = d\,P_{\text{high}} + (1-d)\,P_{\text{low}}, \qquad P_{\text{rms}} = \sqrt{d\,P_{\text{high}}^{2} + (1-d)\,P_{\text{low}}^{2}}, \qquad \frac{I_{\text{rms}}^{2}R}{\bar{I}^{2}R} = \left(\frac{P_{\text{rms}}}{P_{\text{mean}}}\right)^{2}$$

出处：Schneider WP 126[[19]](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)（有效值按电工定义推导）；见 [FAC-17](./17-gpu-rack-power-density.md) 4.1–4.2、5.3。

前提：电压与 PF 近似恒定，周期短于母排与脱扣器分钟级热时间常数。15 min 均值仅看 $`P_{\text{mean}}`$，铜耗正比于 $`I_{\text{rms}}^2`$；FAC-17 5.3 中 80% 均值按 1.25 倍铜耗触发热记忆脱扣。

```text
$ python3 tools/arith.py rms 120 40 0.5
mean 80.0, RMS 89.4, I2R heating x1.25
$ python3 tools/arith.py rms 120 20 0.5
mean 70.0, RMS 86.0, I2R heating x1.51
$ python3 tools/arith.py rms 120 20 0.7
mean 90.0, RMS 101.0, I2R heating x1.26
```

120/40 kW 对半摆动均值 80.0、有效值 89.4 kW，铜耗 1.25 倍；谷值落至 20 kW 放大至 1.51 倍。

## 第 3 章 · 风冷：风量按线性涨，风机功耗按三次方涨

仅穿过服务器的净风量带走热量，旁通与回流只抬高风机功耗。

### 3.1 显热风量（`airflow`）

$$Q = \frac{P}{\rho(h) \cdot c_p \cdot \Delta T}, \qquad \rho(h) = 1.20\,(1 - 2.25577\times10^{-5} h)^{4.25588}$$

出处：Schneider WP 156（125 CFM/kW，折合海平面温升约 14 ℃）[[20]](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN)与标准大气海拔修正；见 [FAC-05](./05-air-cooling-airflow.md) 2.3、3.1。

前提：全显热、$`Q`$ 为净风量（不含旁通回流）。FAC-05 5.4 漏装 9U 盲板致热回流，进风由 23 ℃ 升至 27.7 ℃。

```text
$ python3 tools/arith.py airflow 10 12
2,488 m3/h = 1,464 CFM
$ python3 tools/arith.py airflow 40 15
7,960 m3/h = 4,685 CFM
$ python3 tools/arith.py airflow 10 12 1500
2,880 m3/h = 1,695 CFM
$ python3 tools/arith.py airflow 10 12 2400
3,152 m3/h = 1,855 CFM
```

10 kW（12 ℃）需 2,488 m³/h，40 kW（15 ℃）达 7,960 m³/h；海拔 1,500/2,400 m 升至 2,880/3,152 m³/h。

### 3.2 旁通放大（`bypass`）

$$Q_{\text{supply}} = \frac{Q_{\text{IT}}}{1-\beta}, \qquad \frac{P_{\text{fan}}}{P_{\text{fan},0}} = \frac{1}{(1-\beta)^3}$$

出处：Herrlin PG&E 报告 #0912[[2]](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)；见 FAC-05 3.2。

前提：定阻风道无回流，三次方为功耗上界（受变频下限与效率制约）。PG&E 实测 75% 节电对应 37% 减风，与 2.72 倍压回 1.20 倍非同组数据。

```text
$ python3 tools/arith.py bypass 2487.6 0
supply 2,488 (x1.00), fan power x1.00
$ python3 tools/arith.py bypass 2487.6 0.05
supply 2,619 (x1.05), fan power x1.17
$ python3 tools/arith.py bypass 2488 0.25
supply 3,317 (x1.33), fan power x2.37
$ python3 tools/arith.py bypass 2488 0.4
supply 4,147 (x1.67), fan power x4.63
$ python3 tools/arith.py bypass 2488 0.5
supply 4,976 (x2.00), fan power x8.00
$ python3 tools/arith.py bypass 2487.6 0.632
supply 6,760 (x2.72), fan power x20.07
```

$`Q_{\text{IT}}=2,487.6`$ m³/h（5% 输出 2,619 vs FAC-05 2,618 仅差取整）。旁通 25%/40%/50%/63.2% 对应 2.37/4.63/8.00/20.07 倍风机功。

![旁通占一半，空调风机功耗升到 8 倍](assets/22-facility-arithmetic/fig-04.svg)

### 3.3 风机相似定律（`fan`）

$$\frac{Q_2}{Q_1} = \frac{N_2}{N_1}, \qquad \frac{\Delta P_2}{\Delta P_1} = \left(\frac{N_2}{N_1}\right)^2, \qquad \frac{P_2}{P_1} = \left(\frac{N_2}{N_1}\right)^3$$

出处：NREL 与 DOE FEMP 指南[[21]](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)；见 FAC-05 3.4。

前提：同风机同阻力且密度不变，低速节电略低于三次方。FAC-05 3.4 进风由 25 ℃ 提至 32 ℃，总功由 679.8 升至 812.5 kW，PUE 反由 1.348 降至 1.305（服务器风扇计入分母）。

```text
$ python3 tools/arith.py fan 1.3
flow x1.30, pressure x1.69, power x2.197
$ python3 tools/arith.py fan 0.8
flow x0.80, pressure x0.64, power x0.512
```

转速升 30% 功耗 2.197 倍，降至 80% 剩 0.512 倍。

## 第 4 章 · 液冷与失冷：同一个 P/C，从每分钟几度到每秒几度

液冷把热容从机房缩到冷板，式子不变，时间尺度从分钟压成秒。

### 4.1 冷却液流量（`liquid`）

$$Q_{\text{liq}} = \frac{60 \cdot P_{\text{liq}}}{\rho c_p \cdot \Delta T}$$

出处：[FAC-07](./07-liquid-cooling.md) 1.3；OCP PG25 规范仅限组分与杂质、不给热物性[[22]](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)。

前提：40 ℃ 体积热容 `water40` 4.146、`pg25` 3.987、`oil` 1.754 kJ/(L·K)，$`P_{\text{liq}}`$ 仅计液冷捕获热。未含黏度压降（40 ℃ PG25 黏度 1.45 mPa·s，逾纯水两倍）；FAC-07 5.4 滤芯脏堵令单盘流量由 5.5 跌至 3.9 L/min。

```text
$ python3 tools/arith.py liquid 80 10 water40
115.8 L/min (water40)
$ python3 tools/arith.py liquid 80 10 pg25
120.4 L/min (pg25)
$ python3 tools/arith.py liquid 80 15 water40
77.2 L/min (water40)
$ python3 tools/arith.py liquid 80 15 pg25
80.3 L/min (pg25)
$ python3 tools/arith.py liquid 80 10 oil
273.7 L/min (oil)
$ python3 tools/arith.py liquid 80 10 water
error: could not convert string to float: 'water'
```

液侧 80 kW：10 ℃ 需纯水 115.8 / PG25 120.4 L/min，15 ℃ 降至 77.2 / 80.3 L/min，油冷需 273.7 L/min；介质名拼错报错。

### 4.2 水锤压力（`hammer`）

$$\Delta P = \rho \cdot a \cdot \Delta v$$

出处：儒可夫斯基方程（FAC-07 4.2）；OCP UQD 限值：最大工作压力 6.89 bar、最小爆破压力 20.68 bar[[23]](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)。

前提：瞬时关闭、刚性管，波速 1,200 m/s 为示意值。支路隔离须用秒级电动阀；Frontier（FAC-07 5.3）末端设旁通阀泄压。

```text
$ python3 tools/arith.py hammer 1012 1200 2
surge 24.3 bar
$ python3 tools/arith.py hammer 1012 1200 0.5
surge 6.1 bar
```

PG25 以 2 m/s 瞬截产生 24.3 bar（超爆破线）；截 0.5 m/s 为 6.1 bar（在工作压力内）。

### 4.3 绝热升温速率（`rise`）

$$\frac{dT}{dt} = \frac{60 \cdot P}{C}\quad(\text{℃/min，}P\ \text{取 kW，}C\ \text{取 kJ/℃})$$

出处：Schneider WP 179（100 柜模型）[[3]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)；见 [FAC-08](./08-thermal-ride-through.md) 1.2、4.1，冷板基准见 FAC-07 4.3。

前提：零制冷零散热，有效热容 $`C`$ 随时间由空气表层（单柜 88.6 kJ/℃）扩至气固耦合（274.3 kJ/℃），不含高温漏电与降频。europe-west4-a（FAC-08 5.1）125 min 升至 44 ℃，远慢于绝热值。

```text
$ python3 tools/arith.py rise 1000 27430
2.19 C/min
$ python3 tools/arith.py rise 10 274.3
2.19 C/min
$ python3 tools/arith.py rise 10 88.6
6.77 C/min
$ python3 tools/arith.py rise 40 274.3
8.75 C/min
$ python3 tools/arith.py rise 80 274.3
17.50 C/min
$ python3 tools/arith.py rise 80 481.2
9.98 C/min
$ python3 tools/arith.py rise 0.7 0.1547
271.49 C/min
$ python3 tools/arith.py rise 1 0.1547
387.85 C/min
```

全厅与单柜均为 2.19 ℃/min（快变 6.77，FAC-08 记 6.8）；80 kW 1 吨重柜 9.98（记 10.0）；末两行冷板局部热容 154.7 J/K，除以 60 得 700/1,000 W 加速卡的 4.52 与 6.46 ℃/s。

![热容决定升温速率，从分钟级到秒级](assets/22-facility-arithmetic/fig-05.svg)

### 4.4 分层蓄冷罐容积（`tes`）

$$V_{\text{TES}} = \frac{60 \cdot P_{\text{cool}} \cdot t_{\text{ride}}}{\rho_w c_{p,w} \cdot \Delta T_w \cdot \text{FOM}}$$

出处：CED 分层罐 FOM 85%–95%[[24]](https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf)，对照 WP 179 Table 2[[3]](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)；见 FAC-08 2.3、4.2。

前提：零温漂、斜温层稳定、水泵风机不断电。WP 179 允许进风漂至 32 ℃，低密度容积近乎减半；水泵断电则罐无效（如 europe-west4-a 3 ms 暂降停水泵）。

```text
$ python3 tools/arith.py tes 2000 15 6 0.85
84.4 m3
$ python3 tools/arith.py tes 2000 15 8.3 0.9
57.6 m3
$ python3 tools/arith.py tes 2000 5 8.3 0.9
19.2 m3
$ python3 tools/arith.py tes 400 12 8.3 0.9
9.2 m3
$ python3 tools/arith.py tes 800 12 8.3 0.9
18.4 m3
```

2,000 kW 靠拉大温差与 5 min 快启从 84.4 压至 19.2 m³；末两行零温漂 9.2/18.4 m³ 对照 WP 179 4.9/14.4 m³，审图先定口径。

## 第 5 章 · 灾害与故障域：概率小的事件乘上寿命期和站点数就不小了

本章均设年际、站间与共因/独立部分彼此独立；公开事故显示现场独立性弱于假设。

### 5.1 重现期与寿命期概率（`returnperiod`）

$$P = 1 - \left(1 - \frac{1}{T}\right)^{N \cdot S}$$

出处：USGS 2024 洪水报告（30 年 26% 例）[[25]](https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf)；见 [FAC-10](./10-natural-hazards-siting.md) 1.1–1.2。

前提：各年独立、气候平稳、站点无关。反例：Sandy 路径覆盖约 150 座机房，Battery 站潮位超前纪录 1.33 m（超高上限 0.6 m 的 2.2 倍）。

```text
$ python3 tools/arith.py returnperiod 100 30
P(at least one) = 26.0%
$ python3 tools/arith.py returnperiod 500 30
P(at least one) = 5.8%
$ python3 tools/arith.py returnperiod 585 30
P(at least one) = 5.0%
$ python3 tools/arith.py returnperiod 500 20 10
P(at least one) = 33.0%
$ python3 tools/arith.py returnperiod 100 20 10
P(at least one) = 86.6%
```

30 年百年一遇 26.0%、500 年 5.8%（585 年验算 5.0%）；10 站 20 年在 500/100 年线遇险率达 33.0% 与 86.6%。

### 5.2 光纤往返时延（`rtt`）

$$\text{RTT} = 2\,k\,d\,\frac{n}{c} + 0.2\ \text{ms}$$

出处：Corning SMF-28e 手册（1310 nm 1.4677、1550 nm 1.4682，脚本取 1.468）[[26]](https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf)；见 FAC-11 3.1。

前提：$`k`$ 与 0.2 ms 开销为示意值且不含排队，以路由图与实测 RTT 为准。

```text
$ python3 tools/arith.py rtt 100 1.0
RTT 1.18 ms
$ python3 tools/arith.py rtt 100 1.5
RTT 1.67 ms
$ python3 tools/arith.py rtt 100 2.0
RTT 2.16 ms
```

同步复制尾延迟见 [NET-12](https://zyaochen.github.io/sre-network/12-multi-dc-ha/)。

### 5.3 时延预算下的最大距离（`maxdist`）

$$d_{\max} = \frac{(\text{RTT} - 0.2\ \text{ms}) \cdot c}{2\,k\,n}$$

出处：同 5.2 节[[26]](https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf)；见 FAC-11 3.1（约 2 ms 预算引自 Azure 说明）。

前提：同 5.2 节，此为光速上限，下限由灾害足迹决定（FAC-11 3.2）。

```text
$ python3 tools/arith.py maxdist 2 1.0
max 184 km straight-line
$ python3 tools/arith.py maxdist 2 1.5
max 123 km straight-line
$ python3 tools/arith.py maxdist 2 2.0
max 92 km straight-line
$ python3 tools/arith.py maxdist 1 1.5
max 54 km straight-line
```

取整至公里（对应 FAC-11 的 183.8、122.5、91.9、54.5 km），「100 km 以内」已留绕路余量。

### 5.4 两区共因（`commoncause`）

$$U_{\text{both}} = \beta u + (1 - \beta u)\,\big((1-\beta)u\big)^2$$

出处：NUREG/CR-5485 β 拆分思路[[1]](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)；见 FAC-11 4.1、[SRE-03](https://zyaochen.github.io/sre-runbook/03-failure-domains/) 2.2。

前提：两区 $`u`$ 同、共因独立，β 由事件与共享件估算；反例见 europe-west9 单楼多区停机与蒙特利尔单光缆。

```text
$ python3 tools/arith.py commoncause 0.001 0
both down 1.000e-06 (x1 vs independent)
$ python3 tools/arith.py commoncause 0.001 0.005
both down 5.990e-06 (x6 vs independent)
$ python3 tools/arith.py commoncause 0.001 0.01
both down 1.098e-05 (x11 vs independent)
$ python3 tools/arith.py commoncause 0.001 0.05
both down 5.090e-05 (x51 vs independent)
$ python3 tools/arith.py commoncause 0.001 0.1
both down 1.008e-04 (x101 vs independent)
```

β 为 0/0.5%/1%/5%/10% 对应年停机 0.53/3.15/5.77/26.75/52.99 min，β > 0.90% 即越五个九（5.26 min）。

![共因 1% 时两区同时停机是独立的 11 倍](assets/22-facility-arithmetic/fig-06.svg)

## 第 6 章 · 硬件机群：先看分母和区间，再看点估计

机群统计多设失效率恒定且各件独立；浴缸曲线、批次与固件缺陷会同时打破这两条。

### 6.1 年化失效率与置信区间（`afr`）

$$\text{AFR} = \frac{F}{D / 365}, \qquad \text{区间：}\ \frac{\chi^2_{\alpha/2,\,2F}}{2D/365}\ \text{到}\ \frac{\chi^2_{1-\alpha/2,\,2(F+1)}}{2D/365}$$

出处：Backblaze Q3 2016 公式[[27]](https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/)与 Q2 2026 数据[[28]](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)，NIST 8.4.5.1 卡方区间[[4]](https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm)；见 [FAC-13](./13-hardware-failure-rates.md) 1.1、1.3。

前提：失效率恒定独立（泊松），分母为盘日。ST3000DM001（FAC-13 5.1）2012/2013 年仅 2.7%/5.4%，2014 年飙至 47.2%（2013-05 月度已抬头）。脚本用双侧 95%（零失效上界相当单侧 97.5%），故 1 万/5 万盘日零失效为 13.46%/2.69%，对应 FAC-13 单侧 95% 的 10.93%/2.19%。

```text
$ python3 tools/arith.py afr 1498 31553350
AFR 1.73%, 95% CI [1.65%, 1.82%]
$ python3 tools/arith.py afr 1 10000
AFR 3.65%, 95% CI [0.09%, 20.34%]
$ python3 tools/arith.py afr 3 10920
AFR 10.03%, 95% CI [2.07%, 29.30%]
$ python3 tools/arith.py afr 100 1000000
AFR 3.65%, 95% CI [2.97%, 4.44%]
$ python3 tools/arith.py afr 22 86092
AFR 9.33%, 95% CI [5.85%, 14.12%]
$ python3 tools/arith.py afr 0 10000
AFR 0.00%, 95% CI [0.00%, 13.46%]
$ python3 tools/arith.py afr 0 50000
AFR 0.00%, 95% CI [0.00%, 2.69%]
```

全机群季度区间 1.65%–1.82%；1 万盘日坏 1 块为 0.09%–20.34%，百万盘日收窄至 2.97%–4.44%。第五行 ST10000NM0086（86,092 盘日）下界 5.85% 仍逾全机群 3 倍。

![小样本的 AFR 只能看区间，不能排序](assets/22-facility-arithmetic/fig-07.svg)

### 6.2 MTBF 换算 AFR（`mtbf`）

$$\text{AFR} = 1 - e^{-8760/\text{MTBF}} \approx \frac{8760}{\text{MTBF}}$$

出处：WD HC550 手册（250 万 h、AFR 0.35% 预测值）[[29]](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf)，FAST 2007 现场对照[[30]](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)；见 FAC-13 2.1–2.2。

前提：恒定失效率且工况合手册（220 TB/年、40 ℃）。FAST 2007 约 10 万盘加权更换率 3.01% 为手册 0.88% 的 3.4 倍；32,768 h 固件缺陷到点前不入 AFR。

```text
$ python3 tools/arith.py mtbf 1000000
AFR 0.876% (exponential 0.872%)
$ python3 tools/arith.py mtbf 2500000
AFR 0.350% (exponential 0.350%)
$ python3 tools/arith.py mtbf 621277
AFR 1.410% (exponential 1.400%)
```

100 万 h 对应 0.876%（FAC-13 记 0.88%）；末行反验 Backblaze 1.41% 等效 MTBF 约 62.1 万 h。

### 6.3 Arrhenius 加速因子（`arrhenius`）

$$AF = \exp\left[\Delta H \cdot 11605 \cdot \left(\frac{1}{T_1 + 273.16} - \frac{1}{T_2 + 273.16}\right)\right]$$

出处：NIST 8.1.5.1[[31]](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)；见 [FAC-14](./14-burn-in-acceptance.md) 1.3。

前提：仅适用热激活机理（$`\Delta H`$ 0.3–1.5 eV+），通电小时固件缺陷与数据相关 CPU 算错不受加速。

```text
$ python3 tools/arith.py arrhenius 25 125 0.5
acceleration factor 132.7
$ python3 tools/arith.py arrhenius 25 125 1.0
acceleration factor 17597.0
$ python3 tools/arith.py arrhenius 25 35 0.3
acceleration factor 1.5
$ python3 tools/arith.py arrhenius 25 35 1.0
acceleration factor 3.5
```

前两行核对 NIST（133 与 17,597）；进风 25 → 35 ℃ 加速因子仅 1.5–3.5（FAC-14 记 1.46–3.54）。

### 6.4 抽检样本量（`sample`）

$$n = \left\lceil \frac{\ln(1 - c)}{\ln(1 - p)} \right\rceil$$

出处：NIST 6.2.1[[32]](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm)；见 FAC-14 3.1。

前提：随机独立、测试能触发、见一坏件即拒收。整批共有缺陷抽一台即可；到点固件缺陷须核版本。

```text
$ python3 tools/arith.py sample 0.05 0.95
n = 59
$ python3 tools/arith.py sample 0.01 0.95
n = 299
$ python3 tools/arith.py sample 0.001 0.95
n = 2995
$ python3 tools/arith.py sample 0.01 0.99
n = 459
```

1%/0.1% 缺陷需 299/2,995 台（99% 把握需 459 台），千分位单件缺陷须全检。

### 6.5 备件池（`spares`）

$$\lambda = \frac{N \cdot \text{AFR} \cdot L}{365}, \qquad S = \min\Big\{S : \sum_{k=0}^{S} \frac{e^{-\lambda}\lambda^{k}}{k!} \ge \text{目标}\Big\}$$

出处：NIST 泊松分布[[33]](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm)；见 [FAC-15](./15-repair-rma-spares.md) 3.1–3.5。

前提：失效独立恒速，按拉下件数与实测 $`L`$ 计。三类失效：NFF 抬高拉下率、批次失效致需求增至 7.1 倍（2.6 天见底）、PDX-04 坏断路器超备件。

```text
$ python3 tools/arith.py spares 100000 0.015 14
mean demand 57.53, spares 76
$ python3 tools/arith.py spares 100000 0.015 14 0.999
mean demand 57.53, spares 82
$ python3 tools/arith.py spares 100000 0.015 3
mean demand 12.33, spares 21
$ python3 tools/arith.py spares 100000 0.015 60
mean demand 246.58, spares 284
$ python3 tools/arith.py spares 500 0.015 14
mean demand 0.29, spares 2
$ python3 tools/arith.py spares 100000 0.015 17
mean demand 69.86, spares 90
$ python3 tools/arith.py spares 100000 0.026316 14
mean demand 100.94, spares 125
```

10 万盘（1.5%、14 天）均值 57.53，99%/99.9% 需 76/82 块（3/60 天为 21/284 块）；500 盘需 2 块（0.40%）；合池 17 天 90 块，较 50 站 × 4 块省 55%；末行对应 NFF 43% 的 $`1.5\%/(1-0.43)`$。

### 6.6 紧耦合训练作业串联 MTBF 与无中断存活率（`jobmtbf`）

$$\lambda_{\text{job}} = \frac{N_{\text{node}}}{1000}\cdot\frac{r}{24}, \qquad \text{MTBF}_{\text{job}} = \frac{1}{\lambda_{\text{job}}}, \qquad S(t) = e^{-\lambda_{\text{job}}\,t}$$

出处：Meta RSC 研究（RSC-2 $`r_f = 2.34`$ 次/千节点天）[[34]](https://arxiv.org/abs/2410.21680)与 Llama 3 报告（16,384 卡 54 天 419 次，合 3.79 次/千节点天）[[35]](https://arxiv.org/abs/2407.21783)；见 [FAC-18](./18-gpu-fleet-hardware-failures.md) 1.2–1.3、3.1。

前提：$`N_{\text{node}}`$ 台串联独立恒速；共因与柠檬节点会破坏指数假设（检查点寻优见 CTL-19）。

```text
$ python3 tools/arith.py jobmtbf 2048 2.34 24
job MTBF 5.01 h, 24h survival 0.83%
$ python3 tools/arith.py jobmtbf 2048 2.34 3
job MTBF 5.01 h, 3h survival 54.93%
$ python3 tools/arith.py jobmtbf 4096 2.34 24
job MTBF 2.50 h, 24h survival 0.01%
```

按 2.34 次/千节点天，2,048 台串联 MTBF 仅 5.01 h、24 h 存活 0.83%；4,096 台折半至 2.50 h（按 Llama 3 的 3.79 次代入，2,048 台约 3.09 h）。

### 6.7 轨优化拓扑的分域备机池（`segspares`）

$$\lambda_{\text{seg}} = \frac{N_{\text{seg}}}{1000}\cdot r \cdot L, \qquad S_{\text{seg}} = \min\Big\{S : \sum_{m=0}^{S}\frac{e^{-\lambda_{\text{seg}}}\lambda_{\text{seg}}^{m}}{m!} \ge p_{\text{seg}}\Big\}, \qquad p_{\text{seg}} = p_{\text{all}}^{1/K}$$

出处：泊松分位数同 6.5 节[[33]](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm)，分域约束见 [FAC-18](./18-gpu-fleet-hardware-failures.md) 4.1–4.2、5.3。

前提：$`K`$ 个不可跨借热备域，每域 $`N_{\text{seg}}`$ 台，周转 $`L`$ 天内全集群不断粮联合概率 $`p_{\text{all}}`$。FAC-18 5.3 合池备 48 台（每域 3 台）时 16 域联合满配率仅 6.1%。

```text
$ python3 tools/arith.py segspares 2048 1 2.34 7 0.99
lambda/seg 33.55, 48/seg x 1 = 48 spares (2.34%)
$ python3 tools/arith.py segspares 128 16 2.34 7 0.99
lambda/seg 2.10, 8/seg x 16 = 128 spares (6.25%)
```

2,048 台、7 天周转、99% 联合概率：合池 48 台（2.34%），分 16 段各 8 台共 128 台（6.25%，2.67 倍）。

## 第 7 章 · 容量规划与能效：提前量按增长率的指数算

交付周期定立项时点，电网结构定冷却真实耗水。

### 7.1 容量触发利用率（`trigger`）

$$u^* = \frac{1}{(1+g)^{L}}$$

出处：[FAC-19](./19-power-capacity-supply-chain.md) 4.1–4.3；PJM 2026 夏峰 10 年年均增长 3.6%[[36]](https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf)，NIAC 变压器交期约 120 周（80–210 周）[[37]](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)。

前提：定增长率、一次通电、$`L`$ 取最长关键链。增长误差随提前量放大（缓冲见 [CTL-10](https://zyaochen.github.io/sre-control/10-predictive-scaling-headroom/)），且 $`L`$ 可突变（2022 Dominion 暂停接入）。

```text
$ python3 tools/arith.py trigger 0.036 5
start the next block at 83.8% of current capacity
$ python3 tools/arith.py trigger 0.3 5
start the next block at 26.9% of current capacity
$ python3 tools/arith.py trigger 0.3 3.0833
start the next block at 44.5% of current capacity
$ python3 tools/arith.py trigger 0.3 4.5833
start the next block at 30.0% of current capacity
$ python3 tools/arith.py trigger 0.3 5.5833
start the next block at 23.1% of current capacity
$ python3 tools/arith.py trigger 0.3 7.25
start the next block at 14.9% of current capacity
```

3.6% 增长 83.8% 立项即可，30% 增长 5 年交期须 26.9% 立项；后四行对应 FAC-19 37/55/67/87 个月方案（44.5%/30.0%/23.1%/14.9%）。

![增长 30% 时，交付 5 年要在 26.9% 立项](assets/22-facility-arithmetic/fig-08.svg)

### 7.2 源头水耗（`wue`）

$$\text{WUE}_{\text{source}} = \text{EWIF} \times \text{PUE} + \text{WUE}$$

出处：The Green Grid WP#35（EWIF：风光 0、燃气 0.8、燃煤 2.2、核电 3.3、美国火电 1.8 L/kWh）[[38]](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)；见 FAC-20 1.1–1.3。

前提：EWIF 为电网年均，WUE 分子仅现场加湿冷却用水、分母为 IT 能耗（年报总耗水除以总用电的 1.00 L/kWh 非 WUE）。

```text
$ python3 tools/arith.py wue 0.3 1.15 1.8
WUE_source 2.37 L/kWh
$ python3 tools/arith.py wue 0 1.35 1.8
WUE_source 2.43 L/kWh
$ python3 tools/arith.py wue 0.3 1.15 0
WUE_source 0.30 L/kWh
$ python3 tools/arith.py wue 0 1.35 0
WUE_source 0.00 L/kWh
```

火电下零蒸发风冷（PUE 1.35）源头耗水 2.43 L/kWh 高于蒸发冷却（2.37）；换风光电网才真节水。

## 第 8 章 · 复算脚本 `tools/arith.py`：约定与常见误用

### 8.1 约定与参数签名

脚本仅用标准库；参数按浮点读入、计数取整、比例写小数（5% 写 0.05），非法输入向 stderr 打印 `error: ...` 并退出码 2，无参打印用法。

| 章 | 子命令与参数（`[]` 为默认值） |
|---|---|
| 1 | `nplus <N> [r=1]`、`afterloss <ρ> <k>`、`chain <η...>`、`series <A...>`、`parallel <A...>`、`downtime <A>`、`betakoon <q> <β> <k> <n>` |
| 2 | `relay <确认s> <启动s> <并机s> <步数> <每步s>`、`gensets <站点kW> <单机kW> <f> [r=1]`、`battlife <寿命> <ΔT> <步长>`、`kva3 <V_LL> <A> [f=0.8]`、`neutral <Ia> <Ib> <Ic>`、`rms <P_high> <P_low> [d=0.5]` |
| 3 | `airflow <kW> <ΔT> [海拔m=0]`、`bypass <Q_IT> <β>`、`fan <转速比>` |
| 4 | `liquid <kW> <ΔT> [介质=water40\|pg25\|oil]`、`hammer <ρ> <a> <Δv>`、`rise <kW> <C kJ/℃>`、`tes <kW> <分钟> <ΔT_w> <FOM>` |
| 5 | `returnperiod <T> <年数> [站数=1]`、`rtt <km> <k>`、`maxdist <ms> <k>`、`commoncause <u> <β>` |
| 6 | `afr <失效数> <盘日>`、`mtbf <小时>`、`arrhenius <T1> <T2> <eV>`、`sample <p> [c=0.95]`、`spares <N> <AFR> <天数> [目标=0.99]`、`jobmtbf <节点> <千节点天率> [h=24]`、`segspares <每域节点> <域数> <千节点天率> <天数> [目标=0.99]` |
| 7 | `trigger <g> <L年>`、`wue <WUE> <PUE> <EWIF>` |

在仓库根目录运行单测与异常输入示例：

```text
$ python3 -m unittest discover -s tools -p 'test_arith.py'
........
----------------------------------------------------------------------
Ran 8 tests in 0.003s

OK
```

```text
$ python3 tools/arith.py bypass 2488 1.0
error: bypass share must be in [0, 1)
$ python3 tools/arith.py afterloss 0.5 1
error: need at least 2 systems
$ python3 tools/arith.py nosuch 1
error: unknown command nosuch
```

改动脚本后先跑单测，再核对本篇终端输出。

### 8.2 评审中的六种误用

![算式和现场对不上时，先查哪条前提没成立](assets/22-facility-arithmetic/fig-09.svg)

- **把独立当默认**：`parallel` 与 `returnperiod` 均设独立；存在共用开关柜、保护或同场风暴时改用 `betakoon` / `commoncause` 并由事件记录估 β。
- **用常态率判冗余**：每路 60% 须用 `afterloss` 验失一路值，冷机先按环温降额。
- **电压电流口径混用**：`kva3` 取线电压，三相合计量仍须按相核 `neutral`。
- **把需求当送达**：`airflow` 与 `liquid` 仅算需求，旁通、回流与脏堵定实达量。
- **小样本排序**：`afr` 区间宽数倍时不排序；`mtbf` 仅给出工况内总体均值。
- **把变量当常数**：`trigger` 的 $`L`$ 与 `wue` 的 EWIF 均随电网变，评审须注日期与来源。

算式偏离现场时，先查失效前提，再决定换模型或调参数。

## 第 9 章 · Runbook：容量与设施参数评审核对清单

- [ ] **UPS 模块负载率**：跑 `python3 tools/arith.py nplus <N> <r>` 乘 0.9 红线，实测超线则补模块或迁载（1.1 节）。
- [ ] **失去一路后的负载**：按峰值跑 `python3 tools/arith.py afterloss <ρ> <k>`，超 100% 不放行单路检修，先调平或减载（1.2 节）。
- [ ] **冷机组的 N+1**：按当季设计环温降额冷量算 $`\rho`$ 跑 `afterloss`，超 100% 在热浪前备分级卸载（1.2 节）。
- [ ] **共因进可用性评估**：用 `python3 tools/arith.py betakoon <q> 0.05 <k> <n>` 重算，报告值好逾一个数量级则补共因分析（1.7 节）。
- [ ] **人工接力时长**：跑 `python3 tools/arith.py relay <...>` 并实测人工接力，超老化电池时长 80% 则改规程或加电池（2.1 节）。
- [ ] **柴发额定类型**：按铭牌取 $`f`$ 跑 `python3 tools/arith.py gensets <站点kW> <单机kW> <f>`，装机少于输出不通过（2.2 节）。
- [ ] **电池室温度**：按年均温差跑 `python3 tools/arith.py battlife <寿命> <ΔT> 8`，短于余寿计划提前更换（2.3 节）。
- [ ] **回路与相电流**：取对侧检修时本侧电流跑 `kva3` 与 `neutral`，任一相超当地环温长期电流先调相再检修（2.4–2.5 节）。
- [ ] **液冷流量余量**：跑 `python3 tools/arith.py liquid <kW> <ΔT> pg25`，托盘实测低于输出 90% 查滤芯压差与快插（4.1 节）。
- [ ] **隔离阀动作时间**：跑 `python3 tools/arith.py hammer <ρ> <a> <v>`，超快插最大工作压力须配秒级电动阀（4.2 节）。
- [ ] **失冷窗口与降载阈值**：跑 `python3 tools/arith.py rise <kW> <C>` 算至一级告警分钟数，短于人工响应则改自动降载（4.3 节）。
- [ ] **备件池**：用实测补货周期跑 `python3 tools/arith.py spares <N> <AFR> <天数>`，库存不足或分型号拉下率超基线 2 倍按新 λ 补货（6.5 节）。
- [ ] **容量立项时点**：用实测年增长率与最长交期跑 `python3 tools/arith.py trigger <g> <L>`，当前利用率已超输出即立项下期（7.1 节）。

## 延伸阅读

- [FAC-04｜供电｜设施等级与可用性算术：Tier I–IV、并行维护与容错、单路径负载与组合可用性](./04-tier-availability-math.md)：第 4 章 β 因子与整站串联完整推导。
- [FAC-15｜硬件机群｜维修完整链路：故障判定、RMA、备件池容量与修复时间](./15-repair-rma-spares.md)：备件池满足率曲线与合池取舍。
- [SRE-28｜索引｜可靠性算术速查：七组公式、适用条件与复算脚本](https://zyaochen.github.io/sre-runbook/28-reliability-arithmetic/)：错误预算、串并联与尾延迟算术。
- [CTL-22｜索引｜控制工程算术速查：七组公式、适用条件与复算脚本](https://zyaochen.github.io/sre-control/22-control-arithmetic/)：排队、回路增益与功率封顶算术。

## 参考文献

[1] A. Mosleh, D. M. Rasmuson, F. M. Marshall. Guidelines on Modeling Common-Cause Failures in Probabilistic Risk Assessment, NUREG/CR-5485 (U.S. Nuclear Regulatory Commission, 1998) [https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf](https://nrcoe.inl.gov/publicdocs/CCF/NUREGCR-5485_Guidelines%20on%20Modeling%20Common-Cause%20Failures%20in%20PRA.pdf)

[2] Magnus K. Herrlin. Data Center Air Management Research, Application Assessment Report #0912 (Pacific Gas and Electric Company Emerging Technologies Program / ANCIS Incorporated, 2010) [https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf](https://datacenters.lbl.gov/sites/default/files/AirManagement_Herrlin2010.pdf)

[3] Paul Lin, Simon Zhang, Jim VanGilder. Data Center Temperature Rise During a Cooling System Outage, White Paper 179 Rev 1 (Schneider Electric, 2014) [https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf](https://download.se.com/files?p_Doc_Ref=SPD_DBOY-7CDJNW_EN&p_File_Name=DBOY-7CDJNW_R1_EN.pdf)

[4] NIST/SEMATECH. e-Handbook of Statistical Methods, 8.4.5.1 Constant repair rate (HPP/exponential) model [https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm](https://www.itl.nist.gov/div898/handbook/apr/section4/apr451.htm)

[5] Kevin McCarthy, Victor Avelar. Comparing UPS System Design Configurations, White Paper 75 Rev 4 (Schneider Electric, 2016) [https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_SADE-5TPL8X_EN&p_enDocType=White+Paper&p_File_Name=SADE-5TPL8X_R4_EN.pdf)

[6] My Ton, Brian Fortenbery, William Tschudi. DC Power for Improved Data Center Efficiency (Lawrence Berkeley National Laboratory, 2008) [https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf](https://datacenters.lbl.gov/sites/default/files/DC%20Power%20Demo_2008.pdf)

[7] Luiz André Barroso, Urs Hölzle, Parthasarathy Ranganathan. The Datacenter as a Computer: Designing Warehouse-Scale Machines, Third Edition, Chapter 4: Data Center Basics: Building, Power, and Cooling (Springer, Synthesis Lectures on Computer Architecture, 2019) [https://doi.org/10.1007/978-3-031-01761-2_4](https://doi.org/10.1007/978-3-031-01761-2_4)

[8] IEEE. IEEE 3006.7-2013 Recommended Practice for Determining the Reliability of 7x24 Continuous Power Systems in Industrial and Commercial Facilities (2013) [https://standards.ieee.org/ieee/3006.7/4446/](https://standards.ieee.org/ieee/3006.7/4446/)

[9] W. Pitt Turner IV, John H. Seader, Vince Renaud, Kenneth G. Brill. Tier Classifications Define Site Infrastructure Performance, White Paper TUI3026F (Uptime Institute, 2008) [https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf](https://fsta.dk/wp-content/uploads/2023/07/Tier-Classifications-Define-Site-Infrastructure-Performance.pdf)

[10] Steve Gandy. The Importance Of Considering Common Cause with Redundant Systems (exida, 2023) [https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems](https://www.exida.com/blog/the-importance-of-considering-common-cause-with-redundant-systems)

[11] Brady Eifrid. Understanding NFPA 110, White Paper G26-27 (Rehlko, 2025) [https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf](https://techcomm.rehlko.com/techcomm/pdf/Rehlko_G26-27__Understanding_NFPA%20110_WP.pdf)

[12] Pedro Ponte. Transient Performance of Generating Sets, White Paper 5544386 (Cummins, 2025) [https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf](https://mart.cummins.com/imagelibrary/data/assetfiles/0058623.pdf)

[13] Uptime Institute. Data Center Site Infrastructure Tier Standard: Topology (2018) [https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf](https://uptimeinstitute.com/uptime_assets/d60e4b92ffa912e586a68d76617c4f12c3700681477064382a03207927a1ee96-00001A.pdf)

[14] Victor Avelar, Martin Zacho. Battery Technology for Data Centers: VRLA vs. Li-ion, White Paper 229 Rev 1 (Schneider Electric, 2018) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-A5AJXY_EN)

[15] Legrand (Server Technology, Raritan). The iPDU Handbook: A Definitive Guide to Intelligent Rack Power Distribution, Third Edition (n.d.) [https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf](https://cdn.raritan.com/download/web/iPDU-Handbook-Digital-V1195.pdf)

[16] Thomas A. Domitrovich. 100% vs 80%: Choosing the right OCPD solution (IAEI Magazine, 2016) [https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/](https://iaeimagazine.org/2016/may2016/100-vs-80-choosing-the-right-ocpd-solution/)

[17] ABB. Electrical installation solutions for buildings, technical details: Miniature circuit breakers (2019) [https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf](https://library.e.abb.com/public/028da99019174bc799ebe77eddd21a35/B_EPBP_Cat_2019_01_MCBs_LR.pdf)

[18] Neil Rasmussen. Hazards of Harmonics and Neutral Overloads, White Paper 26 Rev 1 (Schneider Electric, n.d.) [https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN](https://download.schneider-electric.com/files?p_File_Name=SADE-5TNQZ5_R1_EN.pdf&p_Doc_Ref=SPD_SADE-5TNQZ5_EN)

[19] Stuart Sheehan, Allegia (Gia) Wiryawan. Retrofitting Existing Power Systems for AI Clusters, White Paper 126 Version 1 (Schneider Electric, 2025) [https://download.schneider-electric.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper](https://download.schneider-electric.com/files?p_Doc_Ref=SPD_WP126_EN&p_enDocType=White+Paper)

[20] Kevin Brown, Wendy Torell, Victor Avelar. Choosing the Optimal Data Center Power Density, White Paper 156 Rev 0 (Schneider Electric, 2014) [https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN](https://download.se.com/files?p_Doc_Ref=SPD_VAVR-8B3VJQ_EN)

[21] Otto Van Geet, David Sickinger (NREL) & U.S. DOE FEMP. Best Practices Guide for Energy-Efficient Data Center Design, Revised July 2024 (2024) [https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf](https://datacenters.lbl.gov/sites/default/files/2025-07/best-practice-guide-data-center-design.pdf)

[22] Open Compute Project. Base Specification for Single-Phase Propylene Glycol-Based Cold Plate Coolants (PG 25), Version 1.0.0 (2026) [https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/](https://www.opencompute.org/documents/ocp-base-specification-pg25-v1-0-0-final-pdf/)

[23] Open Compute Project. Cooling Environments: Cold Plate Sub-Project Design Specification — Universal Quick Disconnect (UQD), Version 2.0.0 (2026) [https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/](https://www.opencompute.org/documents/ocp-design-spec-uqd-v2-0-0-pdf/)

[24] A. Bhatia. Air Conditioning with Thermal Energy Storage, Course No. M04-028 (CED Engineering, n.d.) [https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf](https://www.cedengineering.ca/userfiles/M04-028%20-%20Air%20Conditioning%20with%20Thermal%20Energy%20Storage.pdf)

[25] Paul A. Ensminger, Daniel M. Wagner, Amanda Whaling. Magnitude and Frequency of Floods in the Coastal Plain Region of Louisiana, 2016, USGS Scientific Investigations Report 2024–5031 (2024) [https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf](https://pubs.usgs.gov/sir/2024/5031/sir20245031.pdf)

[26] Corning. Corning SMF-28e Optical Fiber Product Information, PI1344 (2005) [https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf](https://www.tlc.unipr.it/cucinotta/cfa/datasheet_SMF28e.pdf)

[27] Andy Klein. Backblaze Drive Stats for Q3 2016: Hard Drive Failure Rates (Backblaze Blog, 2016) [https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/](https://www.backblaze.com/blog/hard-drive-failure-rates-q3-2016/)

[28] Backblaze. Backblaze Drive Stats for Q2 2026 (Backblaze Blog, 2026) [https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/](https://www.backblaze.com/blog/backblaze-drive-stats-for-q2-2026/)

[29] Western Digital. Ultrastar DC HC550 Data Sheet [https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf](https://documents.westerndigital.com/content/dam/doc-library/en_us/assets/public/western-digital/product/data-center-drives/ultrastar-dc-hc500-series/data-sheet-ultrastar-dc-hc550.pdf)

[30] Bianca Schroeder, Garth A. Gibson. Disk Failures in the Real World: What Does an MTTF of 1,000,000 Hours Mean to You? (USENIX FAST, 2007) [https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you](https://www.usenix.org/conference/fast-07/disk-failures-real-world-what-does-mttf-1000000-hours-mean-you)

[31] NIST/SEMATECH. e-Handbook of Statistical Methods, 8.1.5.1 Arrhenius [https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm](https://www.itl.nist.gov/div898/handbook/apr/section1/apr151.htm)

[32] NIST/SEMATECH. e-Handbook of Statistical Methods, 6.2.1 What is Acceptance Sampling? [https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm](https://www.itl.nist.gov/div898/handbook/pmc/section2/pmc21.htm)

[33] NIST/SEMATECH. e-Handbook of Statistical Methods, 1.3.6.6.19 Poisson Distribution [https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm](https://www.itl.nist.gov/div898/handbook/eda/section3/eda366j.htm)

[34] Apostolos Kokolis, Michael Kuchnik, John Hoffman et al. Revisiting Reliability in Large-Scale Machine Learning Research Clusters (IEEE HPCA 2025 / arXiv:2410.21680) [https://arxiv.org/abs/2410.21680](https://arxiv.org/abs/2410.21680)

[35] Aaron Grattafiori et al. The Llama 3 Herd of Models (arXiv:2407.21783, 2024) [https://arxiv.org/abs/2407.21783](https://arxiv.org/abs/2407.21783)

[36] PJM Interconnection. 2026 PJM Load Forecast Report, Wayback Machine snapshot (2026) [https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf](https://web.archive.org/web/20261027104947/https://www.pjm.com/-/media/DotCom/library/reports-notices/load-forecast/2026-load-report.pdf)

[37] President's National Infrastructure Advisory Council. Addressing the Critical Shortage of Power Transformers to Ensure Reliability of the U.S. Grid (2024) [https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf](https://www.cisa.gov/sites/default/files/2024-09/NIAC_Addressing%20the%20Critical%20Shortage%20of%20Power%20Transformers%20to%20Ensure%20Reliability%20of%20the%20U.S.%20Grid_Report_06112024_508c_pdf_0.pdf)

[38] The Green Grid. Water Usage Effectiveness (WUE): A Green Grid Data Center Sustainability Metric, White Paper #35 (2011，Internet Archive 存档) [https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE](https://web.archive.org/web/20110618033852/http://www.thegreengrid.org:80/~/media/WhitePapers/WUE)

---

上一篇：[FAC-21｜索引｜设施排障 Runbook 总表与公开设施事故案例库](./21-facility-runbook-index.md) · [目录](./README.md)
