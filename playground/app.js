/* ==========================================================================
   SRE-Facility 手绘交互游乐场 · Modules
   8 个模块：供电链 N+1 / Tier 可用性 / 旁路气流放大 / 回风湿度（简化）/
   机柜三相不均 / GPU 密度跃迁 / 失冷后的热惯性 / 设施剧场。
   数字口径取自 calc/01,03,04,05,08,17 与正文。
   ========================================================================== */
(function () {
  "use strict";

  const PG = window.PG;
  const { appState, awardBadge } = PG;
  const {
    $, esc, f1, toneVar, mkRng, hashSeed,
    sketchLine, sketchArrow, sketchRect, sketchCircle, sketchZigzag, sketchSpeechBubble,
    svgText, measureApprox, formatTs, wrapSvg,
    renderStatusCard, renderExplainer,
    setCaption, setPlaybackUI, stopPlayback,
  } = PG;

  /* =========================================================================
     TAB 0: 供电链 N+1 承受的负载上限（calc/01 module/path load limit）
     ========================================================================= */

  const tabPower = {
    nMod: 4, sys: 2, // systems in distributed redundant
    modLimit() { return this.nMod / (this.nMod + 1); }, // N+r r=1
    pathLimit() { return (this.sys - 1) / this.sys; },
    render() {
      const W = 780, H = 440;
      let svg = "";
      const modCap = this.modLimit(), pathCap = this.pathLimit();

      const bars = [
        { label: `N+1 UPS（${this.nMod} 模块 + 1 冗余）`, cap: modCap, tone: "blue",
          note: `正常运行每模块最多 ${(modCap * 100).toFixed(0)}%，否则失去冗余后剩余模块过 100%` },
        { label: `分布式冗余（${this.sys} 条系统等容量）`, cap: pathCap, tone: "amber",
          note: `每条路径最多 ${(pathCap * 100).toFixed(0)}%，失去一条后剩 ${this.sys - 1} 条满载` },
      ];
      const x0 = 96, x1 = W - 40, yB = 300;
      bars.forEach((b, i) => {
        const y = 120 + i * 130;
        const w = b.cap * (x1 - x0 - 120);
        // capacity (allowed) vs after-loss (100%)
        svg += sketchRect(x0, y, x1 - x0 - 120, 44, { seed: `pw-c-${i}`, fill: "var(--paper-card)", stroke: "var(--ink-muted)", width: 1.6, dashed: "5 4" });
        svg += sketchRect(x0, y, w, 44, { seed: `pw-l-${i}`, fill: toneVar(b.tone, "fill"), stroke: toneVar(b.tone, "stroke"), width: 2, shadow: true });
        svg += svgText(x0 + w / 2, y + 27, `安全上限 ${(b.cap * 100).toFixed(0)}%`, { size: 12, mono: true, weight: 700, fill: toneVar(b.tone, "text") });
        svg += svgText(x0 + x1 - x0 - 120 - 10, y + 27, "冗余失去后 100%", { anchor: "end", size: 10, mono: true, fill: "var(--red-stroke)" });
        svg += svgText(x0, y - 12, b.label, { anchor: "start", size: 12, weight: 700, fill: "var(--ink)" });
        svg += svgText(x0, y + 60, b.note, { anchor: "start", size: 10, fill: "var(--ink-muted)" });
      });

      svg += sketchRect(70, 372, W - 140, 62, { seed: "pw-card", fill: "var(--blue-fill)", stroke: "var(--blue-stroke)", width: 2, shadow: true });
      svg += svgText(94, 398, `冗余不是「多配一份」——是「正常时只许跑到 ${(Math.min(modCap, pathCap) * 100).toFixed(0)}%」`, { anchor: "start", size: 12.5, weight: 700, fill: "var(--ink)" });
      svg += svgText(94, 422, `为失去冗余那一刻留出 100% 的余量——平时省下的容量就是关键时刻还健在的余量`, { anchor: "start", size: 11, fill: "var(--ink-muted)" });

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(
        `冗余的代价提前付：${this.nMod}+1 UPS 平常每模块只能到 ${(modCap * 100).toFixed(0)}%，${this.sys} 路分布式冗余每路只能到 ${(pathCap * 100).toFixed(0)}%。把系统数 / 模块数拖上去看「平时能跑多满」怎么变。`,
        false
      );
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = "供电链 N+1：冗余价是平时的「欠载」";
      $("stage-subtitle").textContent = "失去冗余后要还能 100% 扛起——意味着正常时只能欠载运行";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:var(--blue-stroke)">${(modCap * 100).toFixed(0)}%</span>`;

      $("invariant-panel").innerHTML = renderStatusCard(
        "ok", "供电冗余",
        `每路 ≤ ${(Math.min(modCap, pathCap) * 100).toFixed(0)}%`,
        [
          { label: "UPS N+1", val: `${this.nMod}+1`, cls: "blue" },
          { label: "每模块上限", val: `${(modCap * 100).toFixed(0)}%`, cls: "blue" },
          { label: "分布式路数", val: `${this.sys}N`, cls: "amber" },
          { label: "每路上限", val: `${(pathCap * 100).toFixed(0)}%`, cls: "amber" },
        ]
      );

      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>冗余配置</span></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>UPS 工作模块 = <strong>${this.nMod}</strong>（+1 冗余）</span></div>
          <input class="ctrl-slider" type="range" min="1" max="8" step="1" value="${this.nMod}" data-pw="nMod" /></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>分布式冗余系统数 = <strong>${this.sys}</strong>（2N / 3N…）</span></div>
          <input class="ctrl-slider" type="range" min="2" max="5" step="1" value="${this.sys}" data-pw="sys" /></div>
      `;

      $("explainer-panel").innerHTML = renderExplainer(
        "为什么「冗余配了」还在事故里掉电？",
        `<p>冗余系统真正的承载上限不是额定功率，是「失去最大单份冗余后，剩下的还能 100% 扛起」。如果平时把每条路径都跑到 95%，失去冗余那一刻剩余路径立刻超 100%，触发保护性掉电——冗余形同虚设。</p>
         <ul>
           <li><strong>N+1 UPS</strong>（Schneider WP75）：N 个模块带负载 + 1 冗余，正常时每模块最多 N/(N+1)。2+1 是 67%、3+1 是 75%、4+1 是 80%。</li>
           <li><strong>分布式冗余</strong>：k 条等容量系统，每条最多 (k-1)/k。2N 是 50%、3N 是 67%。</li>
           <li><strong>值班口径</strong>：手册龄负载监控不是盯「额定的 80%」（NEC 降容），是盯「冗余配置允许的安全上限」。</li>
         </ul>`,
        "../01-power-chain/",
        "FAC-01 供电链与容错"
      );

      $("controls-panel").querySelectorAll("[data-pw]").forEach((el) => {
        el.oninput = () => { this[el.dataset.pw] = Number(el.value); this.render(); };
      });
      if (this.sys >= 4) awardBadge("power_4n");
    },
    next() {}, prev() {}, seek() {},
    reset() { stopPlayback(); this.nMod = 4; this.sys = 2; this.render(); },
  };

  /* =========================================================================
     TAB 1: Tier 可用性与停机痛数（calc/04 availability + years_to_recover）
     ========================================================================= */

  const tabTier = {
    availPct: 99.982, outageH: 4,
    downH() { return (1 - this.availPct / 100) * 8760; },
    yearsRecover() { const b = (1 - this.availPct / 100) * 525600; return (this.outageH * 60) / b; },
    render() {
      const W = 780, H = 440;
      const tiers = [
        { name: "Tier I", a: 99.671, up: 28.8 }, { name: "Tier II", a: 99.741, up: 22.0 },
        { name: "Tier III", a: 99.982, up: 1.6 }, { name: "Tier IV", a: 99.995, up: 0.4 },
      ];
      let svg = "";
      const x0 = 96, x1 = W - 40, yBot = 320, yTop = 70;
      const bw = (x1 - x0) / tiers.length / 1.6;
      svg += sketchLine(x0, yBot, x1, yBot, { seed: "tr-ax", stroke: "var(--ink)", width: 2, single: true });
      svg += sketchLine(x0, yBot, x0, yTop, { seed: "tr-ay", stroke: "var(--ink)", width: 2, single: true });
      svg += svgText(x0 - 8, yTop - 4, "可用性对数", { anchor: "end", size: 10, mono: true, fill: "var(--ink-muted)" });

      tiers.forEach((t, i) => {
        const x = x0 + i * ((x1 - x0) / tiers.length) + 8;
        const nines = -Math.log10(1 - t.a / 100);
        const h = (nines / 5) * (yBot - yTop);
        const active = Math.abs(t.a - this.availPct) < 0.001;
        svg += sketchRect(x, yBot - h, bw, h, { seed: `tr-b-${i}`, fill: active ? "var(--amber-fill)" : "var(--paper-card)", stroke: active ? "var(--amber-stroke)" : "var(--ink-muted)", width: active ? 3 : 2 });
        svg += svgText(x + bw / 2, yBot - h - 8, `${t.a}%`, { size: 10, mono: true, weight: 700, fill: "var(--ink)" });
        svg += svgText(x + bw / 2, yBot + 16, t.name, { size: 10.5, weight: 700, fill: active ? "var(--amber-text)" : "var(--ink-muted)" });
        svg += svgText(x + bw / 2, yBot + 32, `${t.up.toFixed(1)} h/yr`, { size: 9, mono: true, fill: "var(--ink-muted)" });
      });

      const yr = this.yearsRecover();
      svg += sketchRect(70, 358, W - 140, 74, { seed: "tr-card", fill: "var(--red-fill)", stroke: "var(--red-stroke)", width: 2, shadow: true });
      svg += svgText(94, 384, `可用性 ${this.availPct}%：年停机预算 ${this.downH().toFixed(1)} h（Uptime 口径）`, { anchor: "start", size: 12.5, mono: true, weight: 700, fill: "var(--ink)" });
      svg += svgText(94, 410, `一次 ${this.outageH}h 停机吃掉 ${(this.outageH / this.downH()).toFixed(1)}× 年预算；要 ${yr.toFixed(0)} 年完美运行才能把累计可用性拉回 ${this.availPct}%`, { anchor: "start", size: 11.5, weight: 700, fill: "var(--red-text)" });

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(
        `每多一个 9，年停机从小时级压到分钟级：Tier III（99.982%）一年 1.6h，一次 ${this.outageH}h 事故用掉 ${(this.outageH / this.downH()).toFixed(1)}× 年预算——之后要 ${yr.toFixed(0)} 年零停机才能把累计平均拉回标称。`,
        yr > 10
      );
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = "Tier 可用性：每多一个 9 是数量级";
      $("stage-subtitle").textContent = "Uptime Tier I–IV 的年停机预算与一次事故要还的年数";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:var(--amber-stroke)">${this.availPct}%</span>`;

      $("invariant-panel").innerHTML = renderStatusCard(
        "ok", "可用性预算", `${this.downH().toFixed(1)} h/yr`,
        [
          { label: "可用性", val: `${this.availPct}%`, cls: "blue" },
          { label: "年停机预算", val: `${this.downH().toFixed(1)} h`, cls: "blue" },
          { label: "本次事故", val: `${this.outageH} h`, cls: "red" },
          { label: "需还", val: `${yr.toFixed(0)} 年`, cls: "red" },
        ]
      );

      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>可用性与事故</span></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>可用性 = <strong>${this.availPct}%</strong>（99.671=TierI / 99.982=TierIII / 99.995=TierIV）</span></div>
          <input class="ctrl-slider" type="range" min="99.671" max="99.995" step="0.001" value="${this.availPct}" data-tr="availPct" /></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>单次停机 = <strong>${this.outageH}</strong> h</span></div>
          <input class="ctrl-slider" type="range" min="0.5" max="12" step="0.5" value="${this.outageH}" data-tr="outageH" /></div>
      `;

      $("explainer-panel").innerHTML = renderExplainer(
        "为什么 Tier 之间的 9 那么贵？",
        `<p>可用性 99.671%（Tier I）到 99.995%（Tier IV）只差 0.3 个百分点，但年停机从 28.8h 压到 0.4h，是 70 倍预算差。多出的每个 9 要求冗余架构、并发可维护、容错——成本也按量级涨。</p>
         <ul>
           <li><strong>Uptime 01/08 白皮书口径</strong>：Tier I ~99.671%、II ~99.741%、III ~99.982%、IV ~99.995%。</li>
           <li><strong>预算思维</strong>：年停机预算是「可用性目标的分母」。一次 4h 事故在 Tier III 上要 45.6 年完美运行才能把累计平均拉回 99.999% ——所以「恢复后的完美运行不算数」才是关键。</li>
           <li><strong>现实</strong>：大多数机房实际能达到 Tier III；Tier IV 的昂贵容错通常只给金融交易、医疗。</li>
         </ul>`,
        "../04-tier-availability-math/",
        "FAC-04 Tier 与可用性数学"
      );

      $("controls-panel").querySelectorAll("[data-tr]").forEach((el) => {
        el.oninput = () => { this[el.dataset.tr] = Number(el.value); this.render(); };
      });
      if (yr > 40) awardBadge("tier_debt");
    },
    next() {}, prev() {}, seek() {},
    reset() { stopPlayback(); this.availPct = 99.982; this.outageH = 4; this.render(); },
  };

  /* =========================================================================
     TAB 2: 旁路气流放大功耗（calc/05 bypass_amplification）
     ========================================================================= */

  const tabBypass = {
    beta: 0.3, qIt: 1000,
    amp() { return 1 / (1 - this.beta); },
    fanMult() { return this.amp() ** 3; },
    rti() { return (1 - this.beta) * 100; },
    render() {
      const W = 780, H = 440;
      let svg = "";
      const amp = this.amp(), fan = this.fanMult();

      const x0 = 96, x1 = W - 40, yBot = 320, yTop = 60;
      svg += sketchLine(x0, yBot, x1, yBot, { seed: "by-ax", stroke: "var(--ink)", width: 2, single: true });
      svg += svgText(x1, yBot + 20, "旁路比例 β →", { anchor: "end", size: 11, mono: true, fill: "var(--ink-muted)" });
      svg += sketchLine(x0, yBot, x0, yTop, { seed: "by-ay", stroke: "var(--ink)", width: 2, single: true });
      svg += svgText(x0 - 8, yTop - 4, "功耗放大", { anchor: "end", size: 11, mono: true, fill: "var(--ink-muted)" });

      // fan power curve vs beta
      let prev = null;
      for (let b = 0; b <= 0.6; b += 0.02) {
        const a = 1 / (1 - b), f = a ** 3;
        const px = x0 + (b / 0.6) * (x1 - x0), py = yBot - (f / 12) * (yBot - yTop);
        if (prev) svg += sketchLine(prev[0], prev[1], px, py, { seed: `by-${(b * 100) | 0}`, stroke: "var(--red-stroke)", width: 2.6, single: true });
        prev = [px, py];
      }
      const mx = x0 + (this.beta / 0.6) * (x1 - x0), my = yBot - (fan / 12) * (yBot - yTop);
      svg += sketchCircle(mx, my, 9, { seed: "by-m", fill: "var(--red-fill)", stroke: "var(--red-stroke)", width: 2.6 });
      svg += svgText(mx + 12, my, `β=${(this.beta * 100).toFixed(0)}% → 风机 ×${fan.toFixed(2)}`, { anchor: "start", size: 11, mono: true, weight: 700, fill: "var(--red-stroke)" });

      svg += sketchRect(70, 358, W - 140, 74, { seed: "by-card", fill: fan > 3 ? "var(--red-fill)" : "var(--green-fill)", stroke: "var(--ink)", width: 2, shadow: true });
      svg += svgText(94, 384, `旁路 β=${(this.beta * 100).toFixed(0)}%：送风要 ${amp.toFixed(2)}×，风机功耗 ×${fan.toFixed(2)}（立方律）`, { anchor: "start", size: 12.5, mono: true, weight: 700, fill: "var(--ink)" });
      svg += svgText(94, 410, `回风温度指数 RTI=${this.rti().toFixed(0)}%：旁路每 10% 都偷走送风量还按立方放大风机能耗`, { anchor: "start", size: 11.5, weight: 700, fill: fan > 3 ? "var(--red-text)" : "var(--green-text)" });

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(
        `架空地板的漏风/开孔让 β=${(this.beta * 100).toFixed(0)}% 的冷风绕过 IT 直接回 AHU。这部分风没带走热但风机照样推——风机功耗按转速立方计，β 30% 就要多付 ${fan.toFixed(2)}× 风机能耗。拖 β 看放大曲线。`,
        fan > 3
      );
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = "旁路气流：漏掉的冷风按立方收费";
      $("stage-subtitle").textContent = "冷风绕过 IT 回 AHU 不只浪费风量，风机功耗按 1/(1−β)³ 放大";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:${fan > 3 ? "var(--red-stroke)" : "var(--green-stroke)"}">×${fan.toFixed(2)}</span>`;

      $("invariant-panel").innerHTML = renderStatusCard(
        fan > 3 ? "warn" : "ok",
        "制冷效率",
        `RTI ${this.rti().toFixed(0)}%`,
        [
          { label: "旁路 β", val: `${(this.beta * 100).toFixed(0)}%`, cls: "red" },
          { label: "送风放大", val: `×${amp.toFixed(2)}`, cls: "amber" },
          { label: "风机功耗", val: `×${fan.toFixed(2)}`, cls: fan > 3 ? "red" : "green" },
          { label: "RTI", val: `${this.rti().toFixed(0)}%`, cls: "blue" },
        ]
      );

      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>机房气流</span></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>旁路比例 β = <strong>${(this.beta * 100).toFixed(0)}%</strong>（架空地板漏风/冷通道开口）</span></div>
          <input class="ctrl-slider" type="range" min="0" max="0.6" step="0.02" value="${this.beta}" data-by="beta" /></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>RTI ≥ 85% 为优、风机 P∝Q³、堵孔即省电</span></div></div>
      `;

      $("explainer-panel").innerHTML = renderExplainer(
        "为什么补上几个开孔就省了大钱？",
        `<p>架空地板的未用开孔、冷通道缺口、机柜间隙让一部分 Cold Aisle 的冷风直接走回 AHU（或短回路），这部分风没穿过 IT 设备没带走热。为了补偿，要么多送风、要么更低送风温——两者都加到电费上。</p>
         <ul>
           <li><strong>RTI（Return Temperature Index）</strong>：β 越高回风越接近送风，RTI=（1−β）%；≥85% 才算气流组织良好。</li>
           <li><strong>立方律</strong>：风机轴功率 ∝ 转速³。β=30% → 关送风 1/(0.7)=1.43× → 风机 1.43³≈2.9×；堵孔到 β=10% 是 1.37×。</li>
           <li><strong>顺手</strong>：顺便抬回风温可以让 chiller 蒸发温度更高、COP 更高，是「同一件事两个收益」。</li>
         </ul>`,
        "../05-air-cooling-airflow/",
        "FAC-05 风冷与气流组织"
      );

      $("controls-panel").querySelectorAll("[data-by]").forEach((el) => {
        el.oninput = () => { this[el.dataset.by] = Number(el.value); this.render(); };
      });
      if (fan > 6) awardBadge("bypass_cube");
    },
    next() {}, prev() {}, seek() {},
    reset() { stopPlayback(); this.beta = 0.3; this.qIt = 1000; this.render(); },
  };

  /* =========================================================================
     TAB 3: 液冷 vs 风冷流量账本（calc/07 flow_lpm_for_kw vs airflow_for_kw）
     ========================================================================= */

  const tabLiquid = {
    kw: 20, liquid: "water", // water vs dielectric
    airflowM3h() { return this.kw / (1.2 * 1.005 * 12) * 3600; }, // deltaT 12C
    liquidLpm() { const cpRho = this.liquid === "water" ? 4.186 : 1.7; return this.kw / (cpRho * 10) * 60; },
    render() {
      const W = 780, H = 440;
      const air = this.airflowM3h(), liq = this.liquidLpm();
      let svg = "";

      const lanes = [
        { icon: "🌬", name: "风冷推走同量热", val: air >= 1000 ? `${(air / 1000).toFixed(1)}K m³/h` : `${air.toFixed(0)} m³/h`, note: this.kw + "kW、ΔT 12°C", tone: "blue" },
        { icon: "💧", name: `${this.liquid === "water" ? "水" : "介电液"}推走同量热`, val: `${liq.toFixed(0)} L/min`, note: this.kw + "kW、ΔT 10K", tone: "teal" },
      ];
      lanes.forEach((l, i) => {
        const y = 120 + i * 130;
        svg += sketchRect(70, y, W - 140, 96, { seed: `lc-${i}`, fill: toneVar(l.tone, "fill"), stroke: toneVar(l.tone, "stroke"), width: 2, shadow: true });
        svg += svgText(96, y + 40, l.icon, { size: 30 });
        svg += svgText(160, y + 34, l.name, { anchor: "start", size: 13, weight: 700, fill: "var(--ink)" });
        svg += svgText(160, y + 62, l.note, { anchor: "start", size: 10.5, mono: true, fill: "var(--ink-muted)" });
        svg += svgText(W - 96, y + 56, l.val, { anchor: "end", size: 17, mono: true, weight: 700, fill: toneVar(l.tone, "text") });
      });

      const ratio = (air / (liq * 1000)) * 1000;
      svg += sketchRect(70, 372, W - 140, 62, { seed: "lc-card", fill: "var(--teal-fill)", stroke: "var(--teal-stroke)", width: 2, shadow: true });
      svg += svgText(94, 398, `液体换热容量比空气高 ~3500×（体积）——同 ${this.kw}kW，风量 ${air.toFixed(0)}m³/h vs 液量 ${liq.toFixed(0)}L/min`, { anchor: "start", size: 12, weight: 700, fill: "var(--ink)" });
      svg += svgText(94, 422, `GPU 上一柜 100kW+ 是风冷的物理上限，液冷把「密度天花板」抬到 140kW/GPU 直接到片`, { anchor: "start", size: 11, fill: "var(--ink-muted)" });

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(
        `${this.kw}kW 机柜：风要推 ${air.toFixed(0)} m³/h（ΔT 12°C），${this.liquid === "water" ? "水" : "介电液"}只要 ${liq.toFixed(0)} L/min（ΔT 10K）——体积流量差 3–4 个数量级。这是液冷能扛 GPU 的物理底牌。切流体看差异。`,
        false
      );
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = "液冷 vs 风冷：换热介质的数量级";
      $("stage-subtitle").textContent = "换热介质差异本质上就是「体积流量差 3 个数量级」——密度上限因此改写";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:var(--teal-stroke)">${this.kw} kW</span>`;

      $("invariant-panel").innerHTML = renderStatusCard(
        "ok", "换热介质", this.liquid === "water" ? "水" : "介电液",
        [
          { label: "热负载", val: `${this.kw} kW`, cls: "blue" },
          { label: "风量", val: `${air.toFixed(0)} m³/h`, cls: "blue" },
          { label: "液量", val: `${liq.toFixed(0)} L/min`, cls: "teal" },
          { label: "体积比", val: `~${(air / liq * 1000 / 1000).toFixed(0)}K×`, cls: "amber" },
        ]
      );

      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>热量与流体</span></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>机柜热负载 = <strong>${this.kw}</strong> kW</span></div>
          <input class="ctrl-slider" type="range" min="5" max="140" step="5" value="${this.kw}" data-lc="kw" /></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>冷却液</span></div>
          <div class="seg-control">
            <button class="seg-btn ${this.liquid === "water" ? "active teal-active" : ""}" data-lc-m="water" type="button">水冷（CDU）</button>
            <button class="seg-btn ${this.liquid === "dielectric" ? "active blue-active" : ""}" data-lc-m="dielectric" type="button">介电液（浸没）</button>
          </div>
        </div>
      `;

      $("explainer-panel").innerHTML = renderExplainer(
        "为什么 100kW 机柜非液冷不可？",
        `<p>空气换热容量 ~1.2 kJ/(m³·K)，水 ~4186 kJ/(m³·K)、介电液 ~1700 kJ/(m³·K)：同热量、同允许温升，液体体积流量是空气的 1/3500。GPU 直接到片冷板把热阻从 「片->散热片->气流->通道->AHU」 缩到「片->冷板->水->CDU」，密度因此能从 20kW 谈到 140kW+。</p>
         <ul>
           <li><strong>冷板液冷</strong>（DGX H100、GB300）：主板不动、冷头贴 GPU/CPU，水 CDU 换热，100–142kW/rack 可量产。</li>
           <li><strong>浸没</strong>：整机泡介电液，连风扇都省，PUE 可到 1.03 但运维与生态仍小众。</li>
           <li><strong>灾备</strong>：漏液检测、快接头、CDU 双供是液冷时代的「新 UPS」。</li>
         </ul>`,
        "../07-liquid-cooling/",
        "FAC-07 液冷与高密度"
      );

      $("controls-panel").querySelectorAll("[data-lc]").forEach((el) => {
        if (el.dataset.lc) el.oninput = () => { this[el.dataset.lc] = Number(el.value); this.render(); };
      });
      $("controls-panel").querySelectorAll("[data-lc-m]").forEach((b) => {
        b.onclick = () => { this.liquid = b.dataset.lcM; this.render(); };
      });
      if (this.kw >= 100) awardBadge("liquid_100kw");
    },
    next() {}, prev() {}, seek() {},
    reset() { stopPlayback(); this.kw = 20; this.liquid = "water"; this.render(); },
  };

  /* =========================================================================
     TAB 4: 机柜三相不均（calc/03 phase_limited_kva + wye_neutral_current）
     ========================================================================= */

  const tabPhase = {
    ia: 20, ib: 12, ic: 6, volts: 208,
    totalKva() { const h = Math.max(this.ia, this.ib, this.ic) / (this.ia + this.ib + this.ic); return (this.volts / Math.sqrt(3)) * 32 / h / 1000; },
    neutral() { // simplified imbalance
      const mean = (this.ia + this.ib + this.ic) / 3;
      return Math.sqrt((this.ia - mean) ** 2 + (this.ib - mean) ** 2 + (this.ic - mean) ** 2);
    },
    render() {
      const W = 780, H = 440;
      let svg = "";
      const phases = [{ n: "A", i: this.ia }, { n: "B", i: this.ib }, { n: "C", i: this.ic }];
      const x0 = 96, x1 = W - 40, yBot = 300, yTop = 70;
      const bw = (x1 - x0) / 3 / 1.8;
      svg += sketchLine(x0, yBot, x1, yBot, { seed: "ph-ax", stroke: "var(--ink)", width: 2, single: true });
      const breaker = 32;
      phases.forEach((p, i) => {
        const x = x0 + i * ((x1 - x0) / 3) + 30;
        const h = (p.i / 40) * (yBot - yTop);
        const over = p.i > breaker * 0.8;
        svg += sketchRect(x, yBot - h, bw, h, { seed: `ph-b-${i}`, fill: over ? "var(--red-fill)" : "var(--green-fill)", stroke: "var(--ink)", width: 2 });
        svg += svgText(x + bw / 2, yBot - h - 8, `${p.i}A`, { size: 12, mono: true, weight: 700, fill: over ? "var(--red-text)" : "var(--green-text)" });
        svg += svgText(x + bw / 2, yBot + 18, `相 ${p.n}`, { size: 11.5, weight: 700, fill: "var(--ink)" });
      });
      const by = yBot - (breaker * 0.8 / 40) * (yBot - yTop);
      svg += sketchLine(x0, by, x1, by, { seed: "ph-lim", stroke: "var(--red-stroke)", width: 2, dashed: "6 4", single: true });
      svg += svgText(x1 - 8, by - 8, `断路器连续负载线 ${(breaker * 0.8).toFixed(0)}A（80% NEC）`, { anchor: "end", size: 10, mono: true, fill: "var(--red-stroke)" });

      const imb = Math.max(this.ia, this.ib, this.ic) / Math.min(this.ia, this.ib, this.ic);
      svg += sketchRect(70, 322, W - 140, 112, { seed: "ph-card", fill: imb > 2 ? "var(--red-fill)" : "var(--green-fill)", stroke: "var(--ink)", width: 2, shadow: true });
      svg += svgText(94, 350, `三相 A=${this.ia}A、B=${this.ib}A、C=${this.ic}A：最重/最轻 = ${imb.toFixed(1)}×`, { anchor: "start", size: 12.5, mono: true, weight: 700, fill: "var(--ink)" });
      svg += svgText(94, 376, `不均谐波中性线回流 ${this.neutral().toFixed(1)}A 有效热；最重的 A 相独断断电`, { anchor: "start", size: 11, fill: "var(--ink)" });
      svg += svgText(94, 402, imb > 2 ? "✗ 不均过大：个别相超限跳闸而其余相仍在安全——把负载在三相之间重新分配" : "✓ 三相均衡：每相都离 NEC 80% 连续负载线有余", { anchor: "start", size: 11.5, weight: 700, fill: imb > 2 ? "var(--red-text)" : "var(--green-text)" });

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(
        `三相 ${this.ia}/${this.ib}/${this.ic}A：最重的 A 相已逼近 25.6A 连续负载线，B、C 还很闲——总功率没超，单相却先跳闸。把负载三相之间调均看断路器压力怎么降。`,
        imb > 2
      );
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = "机柜三相：总功率够，单相也能跳";
      $("stage-subtitle").textContent = "Wye 配电的最重相先触 NEC 80% 连续负载线——总功率口径会骗你";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:${imb > 2 ? "var(--red-stroke)" : "var(--green-stroke)"}">${imb.toFixed(1)}×</span>`;

      $("invariant-panel").innerHTML = renderStatusCard(
        imb > 2 ? "warn" : "ok",
        "三相均衡",
        `最重 ${(Math.max(this.ia, this.ib, this.ic)).toFixed(0)}A`,
        [
          { label: "A/B/C", val: `${this.ia}/${this.ib}/${this.ic} A`, cls: "blue" },
          { label: "最重/最轻", val: `${imb.toFixed(1)}×`, cls: imb > 2 ? "red" : "green" },
          { label: "NEC 连续线", val: `${(breaker * 0.8).toFixed(0)} A`, cls: "amber" },
          { label: "中性线", val: `${this.neutral().toFixed(1)} A`, cls: "" },
        ]
      );

      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>三相负载</span></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>A 相 = <strong>${this.ia}A</strong></span></div>
          <input class="ctrl-slider" type="range" min="2" max="40" step="1" value="${this.ia}" data-ph="ia" /></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>B 相 = <strong>${this.ib}A</strong></span></div>
          <input class="ctrl-slider" type="range" min="2" max="40" step="1" value="${this.ib}" data-ph="ib" /></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>C 相 = <strong>${this.ic}A</strong></span></div>
          <input class="ctrl-slider" type="range" min="2" max="40" step="1" value="${this.ic}" data-ph="ic" /></div>
      `;

      $("explainer-panel").innerHTML = renderExplainer(
        "为什么「总功率没用满」单相却跳了？",
        `<p>Wye 配电每相独立走线、独立过流检测，断路器按「最重相」的连续负载判跳闸（NEC 210.20 连续负载需降容 80%）。如果机柜的大部分 PSU 插在同一相，即使总 kW 看着有余量，那一相先到 80% 线就跳——其余两相「被连坐」。 </p>
         <ul>
           <li><strong>口径</strong>：看 rPDU 的 per-phase 电流，不只是总功率。最重相 / 最轻相 >2× 就值得报警。</li>
           <li><strong>中性线</strong>：三相不均 + 非线性 PSU 谐波会在中性线叠加，过热是隐性火灾源（本案仅示意量级）。</li>
           <li><strong>应对</strong>：上柜前按 PSU 分配到三相；多路 ATS 机柜把 A/B 路也均匀拆开。</li>
         </ul>`,
        "../03-rack-power-budget/",
        "FAC-03 机柜供电预算"
      );

      $("controls-panel").querySelectorAll("[data-ph]").forEach((el) => {
        el.oninput = () => { this[el.dataset.ph] = Number(el.value); this.render(); };
      });
      if (imb > 4) awardBadge("phase_trip");
    },
    next() {}, prev() {}, seek() {},
    reset() { stopPlayback(); this.ia = 20; this.ib = 12; this.ic = 6; this.volts = 208; this.render(); },
  };

  /* =========================================================================
     TAB 5: GPU 机柜密度跃迁（calc/17 density_progression）
     ========================================================================= */

  const tabGpu = {
    sel: 2,
    gen: [
      { name: "通用 IDC", kw: 8.4, note: "Uptime 2020 均值", tone: "green" },
      { name: "DGX H100", kw: 40.8, note: "4×10.2kW/rack", tone: "blue" },
      { name: "GB200 NVL72", kw: 120, note: "NVIDIA 参考架构", tone: "purple" },
      { name: "GB300 NVL72", kw: 142, note: "全液冷 / 后端 DC", tone: "red" },
    ],
    render() {
      const W = 780, H = 440;
      let svg = "";
      const x0 = 96, x1 = W - 40, yBot = 320, yTop = 60;
      const bw = (x1 - x0) / this.gen.length / 1.6;
      svg += sketchLine(x0, yBot, x1, yBot, { seed: "gp-ax", stroke: "var(--ink)", width: 2, single: true });
      svg += sketchLine(x0, yBot, x0, yTop, { seed: "gp-ay", stroke: "var(--ink)", width: 2, single: true });
      svg += svgText(x0 - 8, yTop - 4, "kW/rack", { anchor: "end", size: 11, mono: true, fill: "var(--ink-muted)" });

      this.gen.forEach((g, i) => {
        const x = x0 + i * ((x1 - x0) / this.gen.length) + 8;
        const h = (g.kw / 150) * (yBot - yTop);
        const active = i === this.sel;
        svg += sketchRect(x, yBot - h, bw, h, { seed: `gp-b-${i}`, fill: active ? toneVar(g.tone, "fill") : "var(--paper-card)", stroke: toneVar(g.tone, "stroke"), width: active ? 3 : 2 });
        svg += svgText(x + bw / 2, yBot - h - 8, `${g.kw}`, { size: 11.5, mono: true, weight: 700, fill: toneVar(g.tone, "text") });
        svg += svgText(x + bw / 2, yBot + 16, g.name, { size: 10, weight: 700, fill: active ? "var(--ink)" : "var(--ink-muted)" });
        svg += `<g class="svg-clickable" data-gp="${i}"><rect x="${x - 4}" y="${yTop}" width="${bw + 8}" height="${yBot - yTop}" fill="transparent"/></g>`;
      });

      const g = this.gen[this.sel];
      const growth = (g.kw / 8.4).toFixed(1);
      svg += sketchRect(70, 352, W - 140, 82, { seed: "gp-card", fill: toneVar(g.tone, "fill"), stroke: toneVar(g.tone, "stroke"), width: 2, shadow: true });
      svg += svgText(94, 380, `${g.name}：${g.kw} kW/rack，是通用 IDC 的 ${growth}×`, { anchor: "start", size: 12.5, mono: true, weight: 700, fill: "var(--ink)" });
      svg += svgText(94, 406, `${g.note}。密度每跳一代，供电、制冷、结构、配电拓扑都要重来——GPU 时代设施是被迫重写的`, { anchor: "start", size: 11, fill: "var(--ink)" });

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(
        `${g.name} 机柜 ${g.kw}kW，比通用 IDC 的 8.4kW 高 ${growth}×。密度跃过 ~30kW 风冷就开始不够、~100kW 必须液冷、142kW 连配电都要 400V DC。点不同代看跃迁。`,
        g.kw >= 100
      );
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = "GPU 机柜密度：一代一个数量级台阶";
      $("stage-subtitle").textContent = "8.4kW 通用 → 40.8 DGX H100 → 120/142 GB200/300；每一台阶设施都要重写";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:${toneVar(g.tone, "stroke")}">${g.kw} kW</span>`;

      $("invariant-panel").innerHTML = renderStatusCard(
        "ok", "机柜密度", `${g.kw} kW`,
        [
          { label: "代际", val: g.name, cls: g.tone },
          { label: "密度", val: `${g.kw} kW/rack`, cls: g.kw >= 100 ? "red" : "amber" },
          { label: "vs IDC", val: `×${growth}`, cls: "red" },
          { label: "制冷", val: g.kw >= 100 ? "必须液冷" : g.kw >= 30 ? "液冷优先" : "风冷够用", cls: "blue" },
        ]
      );

      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>机柜代际</span></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>点图上各代机柜切换选中：密度从通用 IDC 的 8.4kW 一路到 GB300 的 142kW</span></div></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>~30kW 风冷拐不过来、~100kW 必须液冷直贴、~140kW 配电也重写</span></div></div>
      `;

      $("explainer-panel").innerHTML = renderExplainer(
        "为什么 GPU 集群的机房是「重新盖一个」？",
        `<p>机柜功率密度五年从 8.4kW 跳到 142kW，是 17 倍。密度每上一个台阶，下层设施就被迫换一整套：风冷的气流组织、液冷的 CDU/快接、配电的电压等级、物理结构的承重。</p>
         <ul>
           <li><strong>通用 IDC</strong>（Uptime 2020）：均值 8.4kW/rack，风冷+传统 rPDU 可撑到约 20-30kW。</li>
           <li><strong>DGX H100</strong>：40.8kW/rack，常规是把冷通道严密封闭+抬高回风温的临限。</li>
           <li><strong>GB200/GB300 NVL72</strong>：120/142kW/rack，必须全液冷直贴、400V HVDC、单机柜 3C 级承重与地板加固。</li>
         </ul>
         <p>这也是为什么微软 Fairwater、Meta tectonic 这些新园是「AI factory」范式——电、水、拓扑一体设计，不是在旧 IDC 里加机柜。</p>`,
        "../17-gpu-rack-power-density/",
        "FAC-17 GPU 机柜供电密度"
      );

      $("stage-host").querySelectorAll("[data-gp]").forEach((gEl) => { gEl.onclick = () => { this.sel = Number(gEl.dataset.gp); this.render(); }; });
      if (g.kw >= 120) awardBadge("gpu_140kw");
    },
    next() { this.sel = (this.sel + 1) % this.gen.length; this.render(); },
    prev() { this.sel = (this.sel - 1 + this.gen.length) % this.gen.length; this.render(); },
    seek(i) { this.sel = i % this.gen.length; this.render(); },
    reset() { stopPlayback(); this.sel = 2; this.render(); },
  };

  /* =========================================================================
     TAB 6: 失冷后的热惯性（calc/08 heat capacity rise rate）
     ========================================================================= */

  const tabThermal = {
    cEff: 400, // kJ/C effective heat capacity per rack
    kw: 20, startC: 22, limitC: 42,
    risePerMin() { return (this.kw / this.cEff) * 60; },
    minutesToLimit() { return ((this.limitC - this.startC) * this.cEff / this.kw) / 60; },
    render() {
      const W = 780, H = 440;
      const rpm = this.risePerMin(), mins = this.minutesToLimit();
      let svg = "";

      const x0 = 96, x1 = W - 40, yBot = 330, yTop = 70;
      const yOf = (c) => yBot - ((c - 20) / 30) * (yBot - yTop);
      const xOf = (m) => x0 + (m / Math.max(4, mins * 1.4)) * (x1 - x0);
      svg += sketchLine(x0, yBot, x1, yBot, { seed: "th-ax", stroke: "var(--ink)", width: 2, single: true });
      svg += svgText(x1, yBot + 20, "分钟 →", { anchor: "end", size: 11, mono: true, fill: "var(--ink-muted)" });
      svg += sketchLine(x0, yBot, x0, yTop, { seed: "th-ay", stroke: "var(--ink)", width: 2, single: true });
      svg += svgText(x0 - 8, yTop - 4, "进风 °C", { anchor: "end", size: 11, mono: true, fill: "var(--ink-muted)" });

      // danger threshold
      const dy = yOf(this.limitC);
      svg += sketchLine(x0, dy, x1, dy, { seed: "th-lim", stroke: "var(--red-stroke)", width: 2.4, dashed: "6 4", single: true });
      svg += svgText(x1 - 8, dy - 8, `IT 硬件关机阈值 ${this.limitC}°C`, { anchor: "end", size: 10.5, mono: true, weight: 700, fill: "var(--red-stroke)" });

      // heat curve
      const rm = Math.max(2, mins * 1.4);
      let prev = null;
      for (let m = 0; m <= rm; m += rm / 40) {
        const c = this.startC + rpm * m;
        const px = xOf(m), py = yOf(Math.min(c, 48));
        if (prev) svg += sketchLine(prev[0], prev[1], px, py, { seed: `th-c${(m * 10) | 0}`, stroke: "var(--amber-stroke)", width: 3, single: true });
        prev = [px, py];
        if (c >= 50) break;
      }
      const fx = xOf(mins), fy = yOf(this.limitC);
      svg += sketchCircle(fx, fy, 9, { seed: "th-f", fill: "var(--red-fill)", stroke: "var(--red-stroke)", width: 2.6 });
      svg += svgText(fx + 12, fy, `${mins.toFixed(1)} 分钟到 ${this.limitC}°C`, { anchor: "start", size: 11, mono: true, weight: 700, fill: "var(--red-stroke)" });

      svg += sketchRect(70, 358, W - 140, 74, { seed: "th-card", fill: mins < 3 ? "var(--red-fill)" : "var(--green-fill)", stroke: "var(--ink)", width: 2, shadow: true });
      svg += svgText(94, 384, `失冷后 ${this.kw}kW 机柜以 ${rpm.toFixed(1)}°C/分 升温：${mins.toFixed(1)} 分钟后到 ${this.limitC}°C 触发硬件保护`, { anchor: "start", size: 12, weight: 700, fill: "var(--ink)" });
      svg += svgText(94, 410, `有效热容 ${(this.cEff).toFixed(0)}kJ/°C = 空气+服务器外壳+钢架耦合——多层分级降载脚本就是抢在这几分钟里` , { anchor: "start", size: 11, fill: "var(--ink-muted)" });

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(
        `冷源断掉的瞬间，机柜不会立刻过热——它按「功率 / 有效热容」的速率线性升温。本档 ${mins.toFixed(1)} 分钟到 ${this.limitC}°C。把功率拖高或有效热容拖小看分钟级窗口怎么收缩——这些分钟就是分级降载脚本能抢回来的时间。`,
        mins < 3
      );
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = "失冷后的热惯性：用分钟换命";
      $("stage-subtitle").textContent = "功率 / 有效热容决定升温速率——分级降载脚本抢的是这几分钟";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:${mins < 3 ? "var(--red-stroke)" : "var(--green-stroke)"}">${mins.toFixed(1)} 分</span>`;

      $("invariant-panel").innerHTML = renderStatusCard(
        mins < 3 ? "violated" : "ok",
        "失冷应对",
        `${mins.toFixed(1)} 分钟窗口`,
        [
          { label: "功率", val: `${this.kw} kW`, cls: "blue" },
          { label: "有效热容", val: `${this.cEff} kJ/°C`, cls: "amber" },
          { label: "升温速率", val: `${rpm.toFixed(1)}°C/min`, cls: "red" },
          { label: "到阈值", val: `${mins.toFixed(1)} min`, cls: mins < 3 ? "red" : "green" },
        ]
      );

      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>机房参数</span></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>热负载 = <strong>${this.kw}</strong> kW/rack</span></div>
          <input class="ctrl-slider" type="range" min="5" max="140" step="5" value="${this.kw}" data-th="kw" /></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>有效热容 = <strong>${this.cEff}</strong> kJ/°C（空气+服务器+钢架耦合）</span></div>
          <input class="ctrl-slider" type="range" min="50" max="2000" step="50" value="${this.cEff}" data-th="cEff" /></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>起始 ${this.startC}°C → 硬件关机 ${this.limitC}°C</span></div></div>
      `;

      $("explainer-panel").innerHTML = renderExplainer(
        "为什么 chiller 挂了机房还能撑几分钟？",
        `<p>机房失冷不是瞬间过热——tons 的金属、冷风、水系统都在储热。「有效热容」把空气 + 服务器外壳 + 机架 + 与其耦合的部分估算成 kJ/°C，升温速率 = 功率 / 热容。这给了自动化脚本与 UPS→柴油机切换抢时间。</p>
         <ul>
           <li><strong>量级</strong>：一机柜 20kW、有效热容 ~400kJ/°C、起始 22°C 到 42°C 限约 5 分钟；上到 GPU 100kW 同级热容就只能撑 1 分钟。</li>
           <li><strong>分级降载</strong>：28°C 转无状态流量、31°C 训练/批处理 ckpt+停、34°C cache drain、37°C storage freeze、40°C 干净关机——每一级抢一段分钟。</li>
           <li><strong>TES</strong>：分层冷冻水罐的 ride-through 把这几分钟再拉长：V = P·t / (ρ·cp·ΔT·FOM)。</li>
         </ul>`,
        "../08-thermal-ride-through/",
        "FAC-08 失冷 ride-through"
      );

      $("controls-panel").querySelectorAll("[data-th]").forEach((el) => {
        el.oninput = () => { this[el.dataset.th] = Number(el.value); this.render(); };
      });
      if (mins < 1) awardBadge("thermal_race");
    },
    next() {}, prev() {}, seek() {},
    reset() { stopPlayback(); this.cEff = 400; this.kw = 20; this.startC = 22; this.limitC = 42; this.render(); },
  };

  /* =========================================================================
     TAB 7: 设施时间剧场
     ========================================================================= */

  const tabTheater = {
    sel: 1,
    items: [
      { icon: "🔌", name: "供电链 N+1", tab: 0, tone: "blue", line: "冗余价是平时欠载" },
      { icon: "🏛", name: "Tier 可用性", tab: 1, tone: "amber", line: "每多一 9 一个数量级" },
      { icon: "🌬", name: "旁路气流", tab: 2, tone: "red", line: "漏风按立方收费" },
      { icon: "💧", name: "液冷液风", tab: 3, tone: "teal", line: "换热介质数量级" },
      { icon: "🔺", name: "三相不均衡", tab: 4, tone: "green", line: "总功率骗你" },
      { icon: "🚀", name: "GPU 密度跃迁", tab: 5, tone: "purple", line: "机房被迫重新写" },
      { icon: "🔥", name: "失冷热惯性", tab: 6, tone: "red", line: "用分钟换命" },
    ],
    render() {
      const W = 780, H = 460;
      let svg = "";
      const x0 = 80, x1 = W - 60, y = 130;
      svg += sketchLine(x0, y, x1, y, { seed: "ft-ax", stroke: "var(--ink)", width: 2.4, single: true });
      svg += sketchArrow(x1 - 20, y, x1, y, { seed: "ft-ax-a", stroke: "var(--ink)", width: 2, single: true });
      this.items.forEach((it, i) => {
        const x = x0 + (i / (this.items.length - 1)) * (x1 - x0);
        const up = i % 2 === 0;
        const yy = up ? y - 40 : y + 40;
        const active = i === this.sel;
        svg += sketchLine(x, y, x, yy + (up ? 10 : -10), { seed: `ft-t-${i}`, stroke: active ? toneVar(it.tone, "stroke") : "var(--paper-border)", width: active ? 2.6 : 1.6 });
        svg += sketchCircle(x, yy, active ? 17 : 12, { seed: `ft-c-${i}`, fill: active ? toneVar(it.tone, "fill") : "var(--paper-card)", stroke: toneVar(it.tone, "stroke"), width: active ? 2.6 : 2, shadow: active });
        svg += svgText(x, yy + 3, it.icon, { size: active ? 14 : 11 });
        svg += `<g class="svg-clickable" data-ft="${i}"><circle cx="${x}" cy="${yy}" r="22" fill="transparent"/></g>`;
        svg += svgText(x, yy + (up ? -24 : 24), it.name, { size: 10.5, weight: 700, fill: active ? toneVar(it.tone, "text") : "var(--ink-muted)" });
      });
      const m = this.items[this.sel];
      svg += sketchRect(80, 230, W - 160, 140, { seed: "ft-card", fill: toneVar(m.tone, "fill"), stroke: toneVar(m.tone, "stroke"), width: 2.4, shadow: true });
      svg += svgText(W / 2, 268, `${m.icon} ${m.name}`, { size: 20, hand: true, weight: 800, fill: toneVar(m.tone, "text") });
      svg += svgText(W / 2, 300, m.line, { size: 13, fill: "var(--ink)" });
      svg += svgText(W / 2, 332, "点上方里程碑切换，或下方按钮直达对应实验", { size: 11.5, mono: true, fill: toneVar(m.tone, "stroke") });
      svg += `<g><rect x="${W / 2 - 190}" y="${H - 42}" width="380" height="30" rx="8" fill="var(--paper-card)" stroke="${toneVar(m.tone, "stroke")}" stroke-width="2"/>`;
      svg += svgText(W / 2, H - 22, "七个设施课题：从供电到热惯性", { size: 12, weight: 700, fill: "var(--ink)" });
      svg += `</g>`;

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(`选中「${m.name}」：${m.line}。`, "设施的可靠性不在「设备好不好」，而在「看不见的默认与失效模式」。");
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = "SRE-Facility 时间剧场：从供电到热惯性";
      $("stage-subtitle").textContent = "从 N+1 的「平时欠载」到失冷的「分钟换命」，每个实验揭开一层被默认藏起来的物理/工程账";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:${toneVar(m.tone, "stroke")}">${m.name}</span>`;

      $("invariant-panel").innerHTML = renderStatusCard("ok", "设施主线", "7 个实验",
        [
          { label: "当前选中", val: m.name, cls: m.tone },
          { label: "主线", val: m.line, cls: "" },
          { label: "直达实验", val: `Tab ${m.tab + 1}`, cls: "blue" },
        ]
      );

      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>进入实验</span></div>
        <div class="ctrl-group"><div class="btn-row">
          <button class="action-btn" data-ft-go="${m.tab}" type="button">打开「${esc(m.name)}」实验 →</button>
        </div></div>
        <div class="ctrl-group"><div class="ctrl-label"><span>点上方任一里程碑圆点切换选中</span></div></div>
      `;

      $("explainer-panel").innerHTML = renderExplainer(
        "为什么按「电—冷—密度—惯性」四路展开？",
        `<p>数据中心设施的可靠性是「供电链 / 制冷链 / 机柜密度 / 失冷 ride-through」四条主线交织出来的，每一步都有被默认假设藏起来的工程账：冗余的真正价、Tier 的预算口径、冷风的立方放大、换热介质的数量级、单相的 NEC 连坐、GPU 的密度跃迁、失冷后的分钟窗口。SRE-Facility 这门课就是把这些账摆到明面上。</p>
         <ul>
           <li><strong>电</strong>：供电链 N+1 与 Tier 可用性给出「安全的常态负载上限」；</li>
           <li><strong>冷</strong>：旁路气流与液冷把「换热」从成本中心变成密度解锁器；</li>
           <li><strong>密度/惯性</strong>：GPU 密度跃迁 + 失冷热惯性是 AI 时代的必修课。</li>
         </ul>`,
        "../README/",
        "SRE-Facility 全书地图"
      );

      $("stage-host").querySelectorAll("[data-ft]").forEach((g) => { g.onclick = () => { this.sel = Number(g.dataset.ft); this.render(); }; });
      $("controls-panel").querySelectorAll("[data-ft-go]").forEach((b) => { b.onclick = () => { PG.switchTab(Number(b.dataset.ftGo)); }; });
      awardBadge("facility_map");
    },
    next() { this.sel = (this.sel + 1) % this.items.length; this.render(); },
    prev() { this.sel = (this.sel - 1 + this.items.length) % this.items.length; this.render(); },
    seek(i) { this.sel = i % this.items.length; this.render(); },
    reset() { stopPlayback(); this.sel = 1; this.render(); },
  };

  /* -- Badges & boot ----------------------------------------------------------- */


  /* =========================================================================
     TAB 09: 前沿新章交互实验台（数字口径 100% 取自对应章节 calc/NN.py 实跑）
     ========================================================================= */
  const FRONTIER_SCENARIOS = [
  {
    "id": "fac23",
    "chapter": "FAC-23",
    "href": "../23-optical-transceivers-link-flap/",
    "name": "16,384 卡集群光模块年化故障率 vs MTBI（calc/23.py）",
    "xLabel": "光模块年化失效率 AFR (%)",
    "yLabel": "机群平均故障间隔 MTBI (小时)",
    "xMin": 0.5,
    "xMax": 3.0,
    "xStep": 0.5,
    "xDefault": 1.5,
    "critX": 1.5,
    "critNote": "800G 名义 1.5%→7.13h",
    "riskName": "全 800G (81,920 只) MTBI (h)",
    "safeName": "Breakout (49,152 只) MTBI (h)",
    "xs": [
      0.5,
      1.0,
      1.5,
      2.0,
      2.5,
      3.0
    ],
    "riskYs": [
      21.39,
      10.69,
      7.13,
      5.35,
      4.28,
      3.56
    ],
    "safeYs": [
      35.64,
      17.82,
      11.88,
      8.91,
      7.13,
      5.94
    ],
    "unit": "h",
    "blurb": "16,384 卡配 81,920 只 800G 模块：AFR 达 1.5% 时每 7.13 小时即坏 1 只（年坏 1,229 只），3.0% 批次退化下缩至 3.56 小时。"
  }
];

  function interpSeries(xs, ys, x) {
    if (x <= xs[0]) return ys[0];
    if (x >= xs[xs.length - 1]) return ys[ys.length - 1];
    for (let i = 0; i < xs.length - 1; i++) {
      if (x >= xs[i] && x <= xs[i + 1]) {
        const t = (x - xs[i]) / (xs[i + 1] - xs[i]);
        return ys[i] + t * (ys[i + 1] - ys[i]);
      }
    }
    return ys[ys.length - 1];
  }

  const tabFrontier = {
    scenIdx: 0,
    x: FRONTIER_SCENARIOS[0].xDefault,
    render() {
      const s = FRONTIER_SCENARIOS[this.scenIdx % FRONTIER_SCENARIOS.length];
      if (this.x < s.xMin || this.x > s.xMax) this.x = s.xDefault;
      const W = 780, H = 430;
      const x0 = 74, x1 = W - 46, y0 = 64, y1 = 286;
      const allYs = [...s.riskYs, ...s.safeYs];
      const minY = Math.min(0, ...allYs);
      const maxY = Math.max(...allYs) * 1.12 || 1;
      const px = (xv) => x0 + ((xv - s.xMin) / (s.xMax - s.xMin)) * (x1 - x0);
      const py = (yv) => y1 - ((yv - minY) / (maxY - minY)) * (y1 - y0);

      let svg = "";
      svg += svgText(W / 2, 24, `${s.chapter} · ${s.name}`, { size: 13.5, weight: 800, fill: "var(--ink)" });
      svg += sketchLine(x0, y1, x1, y1, { seed: `fr-ax-${s.id}`, stroke: "var(--ink)", width: 2, single: true });
      svg += sketchLine(x0, y1, x0, y0, { seed: `fr-ay-${s.id}`, stroke: "var(--ink)", width: 2, single: true });
      svg += svgText(x0 - 10, y0 - 6, s.yLabel, { size: 10, mono: true, fill: "var(--ink-muted)", anchor: "end" });
      svg += svgText((x0 + x1) / 2, y1 + 24, s.xLabel, { size: 10.5, mono: true, fill: "var(--ink-muted)" });

      // 临界参考虚线（不用 sketchZigzag，用标准虚线 + 圆点）
      const cx = px(s.critX);
      svg += sketchLine(cx, y1, cx, y0, { seed: `fr-cr-${s.id}`, stroke: "var(--amber-stroke)", width: 1.8, dashed: "6 4", single: true });
      svg += svgText(Math.min(x1 - 54, Math.max(x0 + 54, cx)), y0 + 10, s.critNote, { size: 10, mono: true, weight: 700, fill: "var(--amber-text)" });

      // 风险曲线（红）与稳态/治理曲线（绿）
      for (let i = 0; i < s.xs.length - 1; i++) {
        svg += sketchLine(px(s.xs[i]), py(s.riskYs[i]), px(s.xs[i + 1]), py(s.riskYs[i + 1]), { seed: `fr-r-${s.id}-${i}`, stroke: "var(--red-stroke)", width: 2.8 });
        svg += sketchLine(px(s.xs[i]), py(s.safeYs[i]), px(s.xs[i + 1]), py(s.safeYs[i + 1]), { seed: `fr-g-${s.id}-${i}`, stroke: "var(--green-stroke)", width: 2.4, dashed: "6 4" });
      }
      const curRisk = interpSeries(s.xs, s.riskYs, this.x);
      const curSafe = interpSeries(s.xs, s.safeYs, this.x);
      const curPx = px(this.x);
      svg += sketchLine(curPx, y1, curPx, y0, { seed: `fr-cur-${s.id}`, stroke: "var(--blue-stroke)", width: 2, dashed: "4 4", single: true });
      svg += sketchCircle(curPx, py(curRisk), 7, { seed: `fr-pr-${s.id}`, fill: "var(--red-fill)", stroke: "var(--red-stroke)", width: 2.4, shadow: true });
      svg += sketchCircle(curPx, py(curSafe), 6, { seed: `fr-pg-${s.id}`, fill: "var(--green-fill)", stroke: "var(--green-stroke)", width: 2.2 });

      // 图例 + 底栏判词
      svg += sketchLine(x0 + 10, y1 + 48, x0 + 38, y1 + 48, { seed: `fr-lr-${s.id}`, stroke: "var(--red-stroke)", width: 2.8, single: true });
      svg += svgText(x0 + 46, y1 + 52, `${s.riskName}: ${curRisk.toFixed(2)}${s.unit}`, { size: 10.5, mono: true, fill: "var(--red-text)", anchor: "start" });
      svg += sketchLine(W / 2 + 10, y1 + 48, W / 2 + 38, y1 + 48, { seed: `fr-lg-${s.id}`, stroke: "var(--green-stroke)", width: 2.4, dashed: "5 3", single: true });
      svg += svgText(W / 2 + 46, y1 + 52, `${s.safeName}: ${curSafe.toFixed(2)}${s.unit}`, { size: 10.5, mono: true, fill: "var(--green-text)", anchor: "start" });

      const crossed = this.x >= s.critX;
      svg += sketchRect(x0, y1 + 72, x1 - x0, 44, {
        seed: `fr-box-${s.id}`,
        fill: crossed ? "var(--red-fill)" : "var(--green-fill)",
        stroke: crossed ? "var(--red-stroke)" : "var(--green-stroke)",
        width: 1.8, shadow: true, rx: 8,
      });
      svg += svgText((x0 + x1) / 2, y1 + 98, crossed ? `⚠ 参数 ${this.x} 已跨过临界区（${s.critNote}）· 对比红/绿曲线落差` : `✓ 参数 ${this.x} 尚处安全区 · 继续向右拖动可触发临界拐点`, {
        size: 11.5, weight: 800, fill: crossed ? "var(--red-text)" : "var(--green-text)",
      });

      $("stage-host").innerHTML = wrapSvg(W, H, svg);
      setCaption(s.blurb, crossed);
      setPlaybackUI(0, 0, false);
      $("stage-title").textContent = `${s.chapter} · ${s.name}`;
      $("stage-subtitle").textContent = "前沿补篇可拖参数实验室 · 红线无治理 vs 绿线护栏口径（全部源自 calc/ 实算）";
      $("stage-header-extra").innerHTML = `<span class="stamp-badge" style="color:${crossed ? "var(--red-stroke)" : "var(--green-stroke)"}">${s.chapter}</span>`;

      $("invariant-panel").innerHTML = renderStatusCard(
        crossed ? "violated" : "ok",
        crossed ? "已跨临界拐点" : "处于稳态安全区",
        `${s.chapter} · x=${this.x}`,
        [
          { label: s.riskName, val: `${curRisk.toFixed(2)}${s.unit}`, cls: "red" },
          { label: s.safeName, val: `${curSafe.toFixed(2)}${s.unit}`, cls: "green" },
          { label: "临界阈值", val: s.critNote, cls: "blue" },
        ]
      );
      if (crossed) awardBadge("frontier_lab");

      const scenButtons = FRONTIER_SCENARIOS.length > 1
        ? `<div class="ctrl-group"><div class="ctrl-label"><span>切换前沿新章场景</span></div><div class="seg-control">${FRONTIER_SCENARIOS.map((sc, i) => `<button class="seg-btn ${i === this.scenIdx ? "active" : ""}" data-fr-sc="${i}" type="button">${esc(sc.chapter)}</button>`).join("")}</div></div>`
        : "";
      $("controls-panel").innerHTML = `
        <div class="panel-heading"><span>前沿新章参数调节</span></div>
        ${scenButtons}
        <div class="ctrl-group">
          <div class="ctrl-label"><span>${esc(s.xLabel)} = <strong>${this.x}</strong></span></div>
          <input type="range" id="fr-slider" min="${s.xMin}" max="${s.xMax}" step="${s.xStep}" value="${this.x}" style="width:100%" />
        </div>
      `;
      $("controls-panel").querySelectorAll("[data-fr-sc]").forEach((b) => {
        b.onclick = () => {
          this.scenIdx = Number(b.dataset.frSc);
          this.x = FRONTIER_SCENARIOS[this.scenIdx].xDefault;
          this.render();
        };
      });
      const sl = $("fr-slider");
      if (sl) sl.oninput = () => { this.x = Number(sl.value); this.render(); };

      $("explainer-panel").innerHTML = renderExplainer(
        `${s.chapter} 为什么必须用定量曲线卡红线？`,
        `<p>${esc(s.blurb)}</p>`,
        s.href,
        `阅读 ${s.chapter} 完整正文章节`
      );
    },
    next() { stopPlayback(); },
    prev() { stopPlayback(); },
    seek() {},
    reset() {
      const s = FRONTIER_SCENARIOS[this.scenIdx % FRONTIER_SCENARIOS.length];
      this.x = s.xDefault;
      this.render();
    },
  };

  const BADGES = {
    power_4n: { icon: "🔌", name: "四路分布式冗余", desc: "把分布式冗余拉到 4N 看每路只许欠载到 75%" },
    tier_debt: { icon: "🏛", name: "还 40 年", desc: "让一次停机要花 40+ 年完美运行才能拉平" },
    bypass_cube: { icon: "🌬", name: "立方放大", desc: "旁路气流推到风机功耗 ×6 以上" },
    liquid_100kw: { icon: "💧", name: "百千伏液", desc: "把单柜拉到 100 kW 看液冷是唯一答案" },
    phase_trip: { icon: "🔺", name: "单相跳闸", desc: "三相不均拉到 4× 让单相越 NEC 线" },
    gpu_140kw: { icon: "🚀", name: "GB300 机柜", desc: "当上 142 kW/rack 级 GPU 机柜" },
    thermal_race: { icon: "🔥", name: "分钟级窗口", desc: "失冷窗口小于 1 分钟看分级降载脚本能抢多久" },
    facility_map: { icon: "🗺", name: "设施地图", desc: "打开设施时间剧场看全书结构" },
    frontier_lab: { icon: "💡", name: "光链路排障通关", desc: "在 FAC-23 实验台看穿万卡 800G 光模块 MTBI 跌破 7 小时" },
  };

  const TABS = [tabPower, tabTier, tabBypass, tabLiquid, tabPhase, tabGpu, tabThermal, tabTheater, tabFrontier];

  const TAB_STATE_FIELDS = {
    0: ["nMod", "sys"],
    1: ["availPct", "outageH"],
    2: ["beta", "qIt"],
    3: ["kw", "liquid"],
    4: ["ia", "ib", "ic", "volts"],
    5: ["sel"],
    6: ["cEff", "kw", "startC", "limitC"],
    7: ["sel"],
    8: ["scenIdx", "x"],
  };

  PG.boot({
    book: { slug: "sre-facility", title: "SRE-Facility", siteTitle: "SRE-Facility", home: "../" },
    tabs: TABS,
    badges: BADGES,
    stateFields: TAB_STATE_FIELDS,
  });
})();
