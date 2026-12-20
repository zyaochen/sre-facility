# SRE-Facility

我写的一本面向 SRE 的数据中心设施与硬件机群电子书。软件层的多副本、多可用区和跨区切流，都默认底下的物理故障域彼此独立；这本书讲的是这个假设在哪里成立、在哪里被悄悄打破。服务器以外有四条物理链：电、冷、建筑与场地、硬件本身。每条链有自己的冗余算术，比如 N+1、2N、Tier 等级和备件比例，也有自己的时间常数，比如 UPS 撑几分钟、失冷后几分钟到告警温度、RMA 几天回来。每篇拆一段链路，讲冗余怎么算、独立性怎么失效、从故障开始到服务受影响之间有几分钟，并配公开事故复盘和一份能照做的 Runbook 清单。全书贯穿四个维度：电力连续性、热余量、物理故障域、硬件可靠性。

全书 23 篇，分供电、制冷、灾害与故障域、硬件机群、AI 设施五个阶段，最后两篇是索引卷：FAC-21 汇总设施排障检查与 47 起公开案例（含 FAC-23 全书共 278 项检查），FAC-22 汇总七组 33 条设施工程公式和复算脚本。

正文在 [`book/`](book/README.md)，从总览 FAC-00 读起，里面有篇目表和按线上症状跳读的路径；各篇末尾有上一篇、目录、下一篇的链接。

在线阅读：<https://zyaochen.github.io/sre-facility/>，带侧边目录、全文搜索、深浅色切换和公式渲染。站点由 `mkdocs.yml` 从 `book/` 生成，推送到 `main` 后由 CI 发布；本地预览：`pip install -r docs-site/requirements.txt && mkdocs serve`。

交互游乐场：<https://zyaochen.github.io/sre-facility/playground/>，纯浏览器绘制的手绘风格交互演示，把供电链 N+1 冗余上限、Tier 可用性预算、旁路气流立方放大、液冷换热数量级、机柜三相不均、GPU 机柜密度跃迁、失冷热惯性窗口、万卡集群 400G/800G 光模块 MTBI 悬崖（FAC-23）等八个设施工程问题做成可拖参数、可回放的实验，另有时间剧场当全书结构总览；附通关徽章与单幅图导出。入口与电子书一致：免装依赖、深浅色初始化、分享链接直达具体实验。

## SRE 系列

这本书讲物理层，和下面几本错开写、互相链接：

- [SRE-RunBook](https://zyaochen.github.io/sre-runbook/)：可靠性目标、故障域方法、RTO/RPO、多活与切流
- [SRE-Network](https://zyaochen.github.io/sre-network/)：从协议栈到万卡集群的网络工程
- [SRE-System](https://zyaochen.github.io/sre-system/)：Linux 内核、容器运行时、Kubernetes 节点与 AI 节点系统
- [SRE-Data](https://zyaochen.github.io/sre-data/)：存储引擎、共识、数据库多活与纠删码
- [SRE-Security](https://zyaochen.github.io/sre-security/)：证书、零信任、访问审计与供应链
- [SRE-Observability](https://zyaochen.github.io/sre-observability/)：遥测采集、时序与日志、元监控
- [SRE-Control](https://zyaochen.github.io/sre-control/)：姊妹书，讲限流、扩缩、发布、功率封顶这些控制器本身
- [SRE-AI Infra](https://zyaochen.github.io/sre-ai-infra/)：GPU 算力池化、万卡训练容错与检查点、在线推理显存与投机解码、模型网关与 Agent 运维治理
- [SRE-Runtime](https://zyaochen.github.io/sre-runtime/)：JVM/Go/Python/Node.js 内存与 GC、进程内并发舱壁、客户端 SDK、消息幂等与在线真实取证
- [SRE-Platform](https://zyaochen.github.io/sre-platform/)：IaC 状态与漂移、CI/CD 自依赖、GitOps 多集群、压测 FinOps、混沌工程与区域级冷启动
- [SRE-Edge](https://zyaochen.github.io/sre-edge/)：全球 Anycast/DNS/多 CDN 调度、多级缓存护源、边缘计算与抗 DDoS、移动端弱网/离线韧性与 95 计费 FinOps

延伸编外体系（4 卷独立手绘插画专著，不写值班 Runbook，与十二卷正传互补互链）：

- [分布式算法演进录](https://zyaochen.github.io/distributed-algorithms/)：1978–2026 分布式共识、复制、事务与形式化验证算法的理论推演、企业魔改与仿真
- [世界级生产事故解剖录](https://zyaochen.github.io/outage-anatomy/)：22 起跨层公开生产大停机的逐分钟全栈解剖、级联分类学与 12 书反查表
- [SRE 架构评审与故障推演](https://zyaochen.github.io/sre-review-drills/)：覆盖全部 12 层的 50 道生产级开放推演题、快速量级估算与三档评估标尺
- [可靠性形式化验证与故障仿真](https://zyaochen.github.io/reliability-verification/)：9 套 CI 实跑 TLA+ 双配置反例与 10 个纯标准库离散事件仿真相变实验
- [生产故障现场取证与排障实录](https://zyaochen.github.io/sre-debugging-labs/)：18 起六大故障域现场破案实录、干扰假线索证伪与确定性取证引擎 `tools/forensics.py`

## 目录结构

| 路径 | 内容 |
|---|---|
| `book/README.md` | FAC-00 总览：四维地图、23 篇篇目、按症状跳读的路径和与其他书的分工 |
| `book/NN-slug.md` | 第 NN 篇，文件名编号与标题里的 `FAC-NN` 一致 |
| `book/assets/NN-slug/fig-KK.svg` | 配图，共 208 张，已提交在仓库里，克隆即可离线看 |
| `figures/NN-slug/KK.json` | 配图 spec：只写一句判断标题、要素、数字和来源，版式由排版引擎生成 |
| `book.json` | 篇号前缀、阶段名与校验机制阈值，由 `tools/check_book.py` 读取；检查脚本、配图构建、站点钩子和 CI 与我的其他书稿仓库共用同一份 |
| `tools/check_book.py` | 全书校验机制：标题格式、开篇与导读、内联引用与参考文献一一对应、配图标题与 spec 对齐、Runbook 清单、篇幅和禁用词 |
| `tools/build_figures.py` | 从 spec 生成 SVG；`--check` 校验已提交的 SVG 与 spec 是否一致 |
| `tools/arith.py` | 复算书里的七组 33 条设施工程算术，只依赖 Python 标准库 |
| `calc/NN.py` | 每篇一个复算脚本（FAC-01～FAC-21、FAC-23），正文里注明「按 `calc/NN.py` 复算」的数字和代码块输出由它打印，只依赖 Python 标准库，在仓库根目录用 `python3 calc/NN.py` 运行 |
| `tools/test_check_book.py`、`tools/test_arith.py` | 上面两个脚本的单测 |
| `mkdocs.yml`、`docs-site/` | 在线阅读站的配置、构建钩子及其单测、样式和锁定依赖 |
| `.github/workflows/` | `check.yml` 跑 ruff、单测和校验机制；`pages.yml` 构建在线版并在推送 `main` 后发布 |

## 怎么检查

```bash
python3 -m unittest discover -s tools      # check_book 与 arith 的单测
python3 -m unittest discover -s docs-site  # MkDocs 构建钩子的单测
python3 tools/check_book.py --all          # 23 篇加总览，共 24 份 Markdown 的门禁
python3 calc/19.py                         # 复算某一篇正文里的全部算例
python3 tools/arith.py afterloss 0.6 2     # 复算示例：两路各带 60%，失去一路后的负载率
```

最后一条输出 `load after one loss 120.0%`：2N 两路各带 60%，平时都在额定以内，失去一路后幸存的一路要扛 120%。FAC-01 讲为什么冗余要按失去一路之后的负载率评审，FAC-22 第 1 章列出同组的其他算式。全部子命令见 `python3 tools/arith.py` 不带参数时打印的说明。

CI 在每次推送和 PR 上运行 `ruff`、单测和 `check_book.py --all`，并用 `mkdocs build --strict` 构建在线版。

## 限制

- 事实只用公开来源：Uptime Institute、ASHRAE、IEC、NFPA、NERC 等机构的标准与报告，会议论文，厂商公告，以及云厂商与运营方公开发布的事故复盘，正文每个事实带内联引用。书里不包含任何私有系统的未公开信息。
- 算例是示意：没有公开出处的参数都标明了「示意」，算式写在正文里，可以用 `tools/arith.py` 或该篇的 `calc/NN.py` 复算。它们不代表任何特定机房或机群的读数，也不能代替设备厂商的选型计算。
- Runbook 命令上线前先演练：`ipmitool`、Redfish 接口、BMC 与 PDU 的字段名随厂商和固件版本变化，阈值也随地区标准变化。切换、断电和固件升级这类操作，先在测试环境或按现场 MOP 核验。
- 配图的排版引擎没有随本仓开源，`tools/build_figures.py` 需要它才能重新生成 SVG；渲染好的 SVG 已全部提交在 `book/assets/` 下，阅读不受影响。

## 许可

[MIT](LICENSE)。正文引用的标准、论文和公开技术报告，版权归原作者所有。
