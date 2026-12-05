(() => {
  "use strict";

  const RECENT_PATHS_KEY = "pyoop_auditor_recent_paths";
  const THEME_KEY = "pyoop_auditor_theme";
  const RING_CIRCUMFERENCE = 2 * Math.PI * 50;
  const PILLAR_TOOLTIPS = {
    encapsulation: "Rewards _protected/__private attributes backed by @property; penalizes public mutable state.",
    polymorphism: "Detects ABC/@abstractmethod contracts, unimplemented abstract methods, and Liskov-safe overrides.",
    inheritance: "Checks cross-module inheritance depth (<= 3), cycles, and non-ABC multiple inheritance.",
    docstrings: "Measures docstring coverage across parsed modules, classes, and public functions/methods.",
    exception_handling: "Flags bare except: clauses, silently swallowed exceptions, and un-reraised broad handlers.",
  };

  const state = {
    report: null,
    chartInstance: null,
    pillarView: "cards",
    archView: "graph",
    activeTab: "overview",
    umlZoom: 1,
    mermaidTheme: null,
    expandedFindings: new Set(),
    expandedSources: new Set(),
    fullFileSources: new Set(),
    sourceCache: new Map(),
    collapsedFiles: new Set(),
    graphMountedForReport: false,
    modalAutoRun: true,
    modalCurrentPath: "",
    modalParentPath: null,
    modalHomePath: "",
    archCssFullscreen: false,
    inspectorVisible: true,
  };

  const els = {
    main: document.getElementById("main-content"),
    srAnnouncer: document.getElementById("sr-announcer"),
    form: document.getElementById("audit-form"),
    pathInput: document.getElementById("project-path-input"),
    recentPathsList: document.getElementById("recent-paths-list"),
    pathErrorMsg: document.getElementById("path-error-msg"),
    headerBrowseBtn: document.getElementById("header-browse-folder-btn"),
    runBtn: document.getElementById("run-audit-btn"),
    runSpinner: document.getElementById("run-spinner"),
    runBtnLabel: document.getElementById("run-btn-label"),
    selfAuditBtn: document.getElementById("self-audit-btn"),
    homeBrowseBtn: document.getElementById("home-browse-folder-btn"),
    homeBrowseLabel: document.getElementById("home-browse-label"),
    homeInAppBrowseBtn: document.getElementById("home-inapp-browse-btn"),
    homeSelfAuditBtn: document.getElementById("home-self-audit-btn"),
    folderModal: document.getElementById("folder-browser-modal"),
    folderModalCard: document.getElementById("folder-modal-card"),
    folderModalCloseBtn: document.getElementById("folder-modal-close-btn"),
    folderModalUpBtn: document.getElementById("folder-modal-up-btn"),
    folderModalHomeBtn: document.getElementById("folder-modal-home-btn"),
    folderModalCurrentPath: document.getElementById("folder-modal-current-path"),
    folderModalPyBadge: document.getElementById("folder-modal-py-badge"),
    folderModalError: document.getElementById("folder-modal-error"),
    folderModalList: document.getElementById("folder-modal-list"),
    folderModalCancelBtn: document.getElementById("folder-modal-cancel-btn"),
    folderModalSelectBtn: document.getElementById("folder-modal-select-btn"),
    exportMenuBtn: document.getElementById("export-menu-btn"),
    exportDropdown: document.getElementById("export-dropdown"),
    exportJsonBtn: document.getElementById("export-json-btn"),
    exportMdBtn: document.getElementById("export-md-btn"),
    exportPngBtn: document.getElementById("export-png-btn"),
    exportMmdBtn: document.getElementById("export-mmd-btn"),
    themeToggleBtn: document.getElementById("theme-toggle-btn"),
    themeIconSun: document.getElementById("theme-icon-sun"),
    themeIconMoon: document.getElementById("theme-icon-moon"),
    themeToggleLabel: document.getElementById("theme-toggle-label"),
    tabsNav: document.getElementById("dashboard-tabs-nav"),
    tabButtons: Array.from(document.querySelectorAll('[role="tab"]')),
    tabPanels: {
      overview: document.getElementById("panel-overview"),
      architecture: document.getElementById("panel-architecture"),
      findings: document.getElementById("panel-findings"),
    },
    tabClassesBadge: document.getElementById("tab-classes-badge"),
    tabFindingsBadge: document.getElementById("tab-findings-badge"),
    statusBanner: document.getElementById("status-banner"),
    parseBanner: document.getElementById("parse-errors-banner"),
    toggleParseBtn: document.getElementById("toggle-parse-errors-btn"),
    parseSummary: document.getElementById("parse-errors-summary"),
    parseChevron: document.getElementById("parse-errors-chevron"),
    parseDetails: document.getElementById("parse-errors-details"),
    parseList: document.getElementById("parse-errors-list"),
    loadingSkeleton: document.getElementById("loading-skeleton"),
    emptyState: document.getElementById("empty-state"),
    resultsContainer: document.getElementById("results-container"),
    scoreRingArc: document.getElementById("score-ring-arc"),
    overallScore: document.getElementById("overall-score-value"),
    overallGrade: document.getElementById("overall-grade-badge"),
    scoreVerdict: document.getElementById("score-verdict-label"),
    statFiles: document.getElementById("stat-files"),
    statModules: document.getElementById("stat-modules"),
    statClasses: document.getElementById("stat-classes"),
    statFindings: document.getElementById("stat-findings"),
    auditedRoot: document.getElementById("audited-root-label"),
    copyRootBtn: document.getElementById("copy-root-btn"),
    pillarViewCardsBtn: document.getElementById("pillar-view-cards-btn"),
    pillarViewBarBtn: document.getElementById("pillar-view-bar-btn"),
    pillarViewRadarBtn: document.getElementById("pillar-view-radar-btn"),
    pillarCardsView: document.getElementById("pillar-cards-view"),
    pillarCardsGrid: document.getElementById("pillar-cards-grid"),
    pillarChartView: document.getElementById("pillar-chart-view"),
    chartCanvas: document.getElementById("pillars-chart"),
    topWinsSection: document.getElementById("top-wins-section"),
    topWinsHeadline: document.getElementById("top-wins-headline"),
    topWinsGainBadge: document.getElementById("top-wins-gain-badge"),
    topWinsList: document.getElementById("top-wins-list"),
    strengthsList: document.getElementById("strengths-list"),
    weaknessesList: document.getElementById("weaknesses-list"),
    strengthsBadge: document.getElementById("strengths-count-badge"),
    weaknessesBadge: document.getElementById("weaknesses-count-badge"),
    archViewGraphBtn: document.getElementById("arch-view-graph-btn"),
    archViewUmlBtn: document.getElementById("arch-view-uml-btn"),
    archViewSourceBtn: document.getElementById("arch-view-source-btn"),
    archExplorerCard: document.getElementById("arch-explorer-card"),
    toggleInspectorBtn: document.getElementById("toggle-inspector-btn"),
    archFullscreenBtn: document.getElementById("arch-fullscreen-btn"),
    fullscreenIconEnter: document.getElementById("fullscreen-icon-enter"),
    fullscreenIconExit: document.getElementById("fullscreen-icon-exit"),
    fullscreenBtnLabel: document.getElementById("fullscreen-btn-label"),
    archGraphView: document.getElementById("arch-graph-view"),
    archUmlView: document.getElementById("arch-uml-view"),
    cyGraphCanvas: document.getElementById("cy-graph-canvas"),
    graphToolbar: document.getElementById("arch-graph-toolbar"),
    inspectorPanel: document.getElementById("class-inspector-panel"),
    umlZoomInBtn: document.getElementById("uml-zoom-in-btn"),
    umlZoomOutBtn: document.getElementById("uml-zoom-out-btn"),
    umlZoomResetBtn: document.getElementById("uml-zoom-reset-btn"),
    mermaidView: document.getElementById("mermaid-diagram-view"),
    mermaidRaw: document.getElementById("mermaid-raw-view"),
    copyMermaidBtn: document.getElementById("copy-mermaid-btn"),
    findingsToolbar: document.getElementById("findings-toolbar"),
    findingsZeroState: document.getElementById("findings-zero-state"),
    findingsZeroDetail: document.getElementById("findings-zero-detail"),
    filterRule: document.getElementById("filter-rule"),
    filterSeverity: document.getElementById("filter-severity"),
    filterSort: document.getElementById("filter-sort"),
    filterGroupFile: document.getElementById("filter-group-file"),
    filterShowSource: document.getElementById("filter-show-source"),
    filterSearch: document.getElementById("filter-search"),
    findingsListContainer: document.getElementById("findings-list-container"),
    findingsCountLabel: document.getElementById("findings-count-label"),
  };

  function escapeHtml(text) {
    return String(text)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function prefersReducedMotion() {
    return Boolean(
      window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
  }

  function announce(message) {
    if (els.srAnnouncer) {
      els.srAnnouncer.textContent = message;
    }
  }

  function scoreTone(score) {
    if (score >= 85) return "good";
    if (score >= 70) return "warn";
    return "bad";
  }

  function isDarkMode() {
    return document.documentElement.classList.contains("dark");
  }

  function syncThemeButton() {
    const dark = isDarkMode();
    if (els.themeToggleBtn) {
      els.themeToggleBtn.setAttribute("aria-pressed", String(dark));
    }
    if (els.themeIconSun) els.themeIconSun.classList.toggle("hidden", !dark);
    if (els.themeIconMoon) els.themeIconMoon.classList.toggle("hidden", dark);
    if (els.themeToggleLabel) {
      els.themeToggleLabel.textContent = dark ? "Light" : "Dark";
    }
  }

  function applyTheme(theme, { persist = true } = {}) {
    const isDark = theme === "dark";
    document.documentElement.classList.toggle("dark", isDark);
    document.documentElement.dataset.theme = isDark ? "dark" : "light";
    if (persist) {
      try {
        localStorage.setItem(THEME_KEY, isDark ? "dark" : "light");
      } catch {
        // Ignore storage errors in restricted contexts.
      }
    }
    syncThemeButton();

    if (state.report) {
      const clamped = Math.max(0, Math.min(100, Number(state.report.score.overall_score || 0)));
      if (els.scoreRingArc) {
        els.scoreRingArc.setAttribute("stroke", toneStrokeHex(scoreTone(clamped)));
      }
      if (state.pillarView !== "cards") {
        renderChart(state.report.score.rule_results);
      }
      if (window.ClassGraph && typeof window.ClassGraph.setTheme === "function") {
        window.ClassGraph.setTheme(isDark);
      }
      renderMermaid(state.report.graph.mermaid_public || state.report.graph.mermaid);
    }
    announce(`Switched to ${isDark ? "dark" : "light"} mode.`);
  }

  function toneStrokeHex(tone) {
    const dark = isDarkMode();
    if (tone === "good") return dark ? "#34d399" : "#059669";
    if (tone === "warn") return dark ? "#fbbf24" : "#d97706";
    return dark ? "#fb7185" : "#e11d48";
  }

  function verdictText(score) {
    if (score >= 90) return "Exemplary OOP architecture";
    if (score >= 80) return "Strong OOP adherence with minor polish opportunities";
    if (score >= 70) return "Moderate OOP adherence — targeted refactoring advised";
    return "High architectural debt — prioritize top refactoring wins";
  }

  function findingKey(finding) {
    return `${finding.rule_name}|${finding.file_path}|${finding.line_number}|${finding.message}`;
  }

  function saveRecentPath(pathValue) {
    const trimmed = String(pathValue || "").trim();
    if (!trimmed) return;
    try {
      const raw = localStorage.getItem(RECENT_PATHS_KEY);
      const existing = raw ? JSON.parse(raw) : [];
      const updated = [trimmed, ...existing.filter((p) => p !== trimmed)].slice(0, 5);
      localStorage.setItem(RECENT_PATHS_KEY, JSON.stringify(updated));
      renderRecentPaths();
    } catch {
      // Ignore storage errors in restricted contexts.
    }
  }

  function renderRecentPaths() {
    if (!els.recentPathsList) return;
    try {
      const raw = localStorage.getItem(RECENT_PATHS_KEY);
      const paths = raw ? JSON.parse(raw) : [];
      els.recentPathsList.innerHTML = paths
        .map((p) => `<option value="${escapeHtml(p)}"></option>`)
        .join("");
    } catch {
      els.recentPathsList.innerHTML = "";
    }
  }

  function setPathError(message) {
    if (!message) {
      els.pathErrorMsg.classList.add("hidden");
      els.pathErrorMsg.textContent = "";
      els.pathInput.classList.remove("border-rose-500", "focus:border-rose-500");
      return;
    }
    els.pathErrorMsg.textContent = message;
    els.pathErrorMsg.classList.remove("hidden");
    els.pathInput.classList.add("border-rose-500", "focus:border-rose-500");
  }

  function showStatus(message, kind = "info") {
    els.statusBanner.textContent = message;
    els.statusBanner.className = "rounded-lg border px-4 py-3 text-sm";
    if (kind === "error") {
      els.statusBanner.classList.add(
        "border-rose-500/40",
        "bg-rose-50",
        "text-rose-800",
        "dark:bg-rose-950/40",
        "dark:text-rose-200"
      );
    } else {
      els.statusBanner.classList.add(
        "border-indigo-500/40",
        "bg-indigo-50",
        "text-indigo-800",
        "dark:bg-indigo-950/40",
        "dark:text-indigo-200"
      );
    }
  }

  function clearStatus() {
    els.statusBanner.className = "hidden rounded-lg border px-4 py-3 text-sm";
    els.statusBanner.textContent = "";
  }

  function setLoading(isLoading) {
    els.runBtn.disabled = isLoading;
    els.selfAuditBtn.disabled = isLoading;
    els.runSpinner.classList.toggle("hidden", !isLoading);
    els.runBtnLabel.textContent = isLoading ? "Auditing..." : "Run Audit";
    els.main.setAttribute("aria-busy", String(isLoading));
    if (isLoading) {
      els.emptyState.classList.add("hidden");
      els.resultsContainer.classList.add("hidden");
      els.loadingSkeleton.classList.remove("hidden");
    } else {
      els.loadingSkeleton.classList.add("hidden");
    }
  }

  function copyTextWithFeedback(btn, text, successLabel = "Copied!") {
    if (!text || !navigator.clipboard) return;
    navigator.clipboard.writeText(text).then(() => {
      const prev = btn.textContent;
      btn.textContent = successLabel;
      setTimeout(() => {
        btn.textContent = prev;
      }, 1500);
    });
  }

  function buildHashString() {
    if (state.activeTab !== "findings") {
      return `#${state.activeTab}`;
    }
    const params = new URLSearchParams();
    if (els.filterRule.value !== "all") params.set("rule", els.filterRule.value);
    if (els.filterSeverity.value !== "all") params.set("sev", els.filterSeverity.value);
    if (els.filterSearch.value.trim()) params.set("q", els.filterSearch.value.trim());
    if (els.filterSort && els.filterSort.value !== "impact") params.set("sort", els.filterSort.value);
    if (els.filterGroupFile && els.filterGroupFile.checked) params.set("group", "file");
    if (els.filterShowSource && els.filterShowSource.checked) params.set("source", "1");
    const qs = params.toString();
    return qs ? `#findings?${qs}` : "#findings";
  }

  function syncUrlHash() {
    if (!state.report) return;
    const nextHash = buildHashString();
    if (window.location.hash !== nextHash) {
      window.history.replaceState(null, "", nextHash);
    }
  }

  function applyHashRoute(hashText) {
    const cleaned = String(hashText || "").replace(/^#/, "");
    if (!cleaned) return;
    const [tabPart, queryPart] = cleaned.split("?");
    const validTabs = ["overview", "architecture", "findings"];
    const targetTab = validTabs.includes(tabPart) ? tabPart : "overview";

    if (targetTab === "findings" && queryPart) {
      const params = new URLSearchParams(queryPart);
      if (params.has("rule")) {
        const ruleVal = params.get("rule");
        if ([...els.filterRule.options].some((o) => o.value === ruleVal)) {
          els.filterRule.value = ruleVal;
        }
      }
      if (params.has("sev")) {
        const sevVal = params.get("sev");
        if ([...els.filterSeverity.options].some((o) => o.value === sevVal)) {
          els.filterSeverity.value = sevVal;
        }
      }
      if (params.has("q")) {
        els.filterSearch.value = params.get("q") || "";
      }
      if (params.has("sort") && els.filterSort) {
        const sortVal = params.get("sort");
        if ([...els.filterSort.options].some((o) => o.value === sortVal)) {
          els.filterSort.value = sortVal;
        }
      }
      if (els.filterGroupFile) {
        els.filterGroupFile.checked = params.get("group") === "file";
      }
      if (els.filterShowSource) {
        els.filterShowSource.checked = params.get("source") === "1";
      }
    }

    switchTab(targetTab, { updateHash: false });
  }

  function mountOrResizeGraph() {
    if (!state.report || !window.ClassGraph) return;
    if (!state.graphMountedForReport) {
      window.ClassGraph.mount(els.cyGraphCanvas, state.report.graph, {
        toolbarEl: els.graphToolbar,
        inspectorEl: els.inspectorPanel,
        findings: state.report.score.findings || [],
        reducedMotion: prefersReducedMotion(),
        isDark: isDarkMode(),
        onOpenFindingsForFile: (filePath) => {
          els.filterRule.value = "all";
          els.filterSeverity.value = "all";
          els.filterSearch.value = filePath.split("/").slice(-1)[0] || filePath;
          switchTab("findings");
          renderFindingsList();
        },
        onOpenFinding: (finding) => {
          const findings = state.report.score.findings || [];
          const idx = findings.findIndex((f) => findingKey(f) === findingKey(finding));
          if (idx >= 0) {
            jumpToFindingIndex(idx);
          }
        },
      });
      state.graphMountedForReport = true;
    } else if (typeof window.ClassGraph.resize === "function") {
      window.ClassGraph.resize();
    }
  }

  function isArchFullscreen() {
    return (
      (els.archExplorerCard && document.fullscreenElement === els.archExplorerCard) ||
      state.archCssFullscreen
    );
  }

  function syncArchFullscreenUi() {
    const active = isArchFullscreen();
    if (els.archExplorerCard) {
      els.archExplorerCard.classList.toggle("arch-fullscreen", active);
    }
    document.body.classList.toggle("overflow-hidden", state.archCssFullscreen);
    if (els.archFullscreenBtn) {
      els.archFullscreenBtn.setAttribute("aria-pressed", String(active));
    }
    if (els.fullscreenIconEnter) els.fullscreenIconEnter.classList.toggle("hidden", active);
    if (els.fullscreenIconExit) els.fullscreenIconExit.classList.toggle("hidden", !active);
    if (els.fullscreenBtnLabel) {
      els.fullscreenBtnLabel.textContent = active ? "Exit Full Screen" : "Full Screen";
    }
    requestAnimationFrame(() => {
      if (window.ClassGraph && state.graphMountedForReport && typeof window.ClassGraph.resize === "function") {
        window.ClassGraph.resize();
      }
    });
  }

  async function enterArchFullscreen() {
    if (!els.archExplorerCard) return;
    if (typeof els.archExplorerCard.requestFullscreen === "function") {
      try {
        await els.archExplorerCard.requestFullscreen();
        syncArchFullscreenUi();
        return;
      } catch {
        // Fall back to full-viewport CSS mode if browser blocks native Fullscreen API.
      }
    }
    state.archCssFullscreen = true;
    syncArchFullscreenUi();
  }

  async function exitArchFullscreen() {
    if (document.fullscreenElement && typeof document.exitFullscreen === "function") {
      try {
        await document.exitFullscreen();
      } catch {
        // Ignore exit failures and ensure CSS fallback state resets.
      }
    }
    state.archCssFullscreen = false;
    syncArchFullscreenUi();
  }

  function toggleArchFullscreen() {
    if (isArchFullscreen()) {
      exitArchFullscreen();
    } else {
      enterArchFullscreen();
    }
  }

  function switchTab(tabName, { updateHash = true } = {}) {
    if (!els.tabPanels[tabName]) return;
    if (tabName !== "architecture" && isArchFullscreen()) {
      exitArchFullscreen();
    }
    state.activeTab = tabName;

    els.tabButtons.forEach((btn) => {
      const active = btn.getAttribute("data-tab") === tabName;
      btn.setAttribute("aria-selected", String(active));
      btn.setAttribute("tabindex", active ? "0" : "-1");
    });

    Object.entries(els.tabPanels).forEach(([key, panel]) => {
      panel.classList.toggle("hidden", key !== tabName);
    });

    if (tabName === "architecture" && state.archView === "graph") {
      requestAnimationFrame(() => mountOrResizeGraph());
    }
    if (tabName === "findings") {
      renderFindingsList();
    }
    if (updateHash) {
      syncUrlHash();
    }
  }

  function animateScoreGauge(targetScore, grade) {
    const clamped = Math.max(0, Math.min(100, Number(targetScore || 0)));
    const tone = scoreTone(clamped);
    const strokeColor = toneStrokeHex(tone);

    els.scoreRingArc.setAttribute("stroke", strokeColor);
    els.scoreRingArc.setAttribute("stroke-dasharray", RING_CIRCUMFERENCE.toFixed(3));

    els.overallGrade.textContent = grade;
    els.overallGrade.className = `font-mono text-2xl font-bold tone-${tone}`;
    els.scoreVerdict.textContent = verdictText(clamped);
    els.scoreVerdict.className = `mt-1 text-xs font-medium tone-${tone}`;

    const finalOffset = RING_CIRCUMFERENCE * (1 - clamped / 100);
    if (prefersReducedMotion()) {
      els.scoreRingArc.style.strokeDashoffset = finalOffset.toFixed(3);
      els.overallScore.textContent = clamped.toFixed(1);
      return;
    }

    const durationMs = 600;
    const startTime = performance.now();
    function tick(now) {
      const t = Math.min(1, (now - startTime) / durationMs);
      const eased = 1 - Math.pow(1 - t, 3);
      const currentVal = clamped * eased;
      const offset = RING_CIRCUMFERENCE * (1 - currentVal / 100);
      els.scoreRingArc.style.strokeDashoffset = offset.toFixed(3);
      els.overallScore.textContent = currentVal.toFixed(1);
      if (t < 1) {
        requestAnimationFrame(tick);
      } else {
        els.overallScore.textContent = clamped.toFixed(1);
      }
    }
    requestAnimationFrame(tick);
  }

  function renderParseErrors(parseErrors) {
    if (!parseErrors || parseErrors.length === 0) {
      els.parseBanner.classList.add("hidden");
      els.parseList.innerHTML = "";
      return;
    }

    els.parseBanner.classList.remove("hidden");
    els.parseSummary.textContent = `${parseErrors.length} file(s) failed AST parsing and were skipped gracefully`;
    els.parseList.innerHTML = parseErrors
      .map((err) => {
        const line = err.line_number ? `:${err.line_number}` : "";
        return `<li><span class="text-amber-700 dark:text-amber-300">${escapeHtml(err.file_path)}${escapeHtml(line)}</span> — ${escapeHtml(err.reason)}</li>`;
      })
      .join("");
  }

  function renderPillarCards(ruleResults) {
    els.pillarCardsGrid.innerHTML = ruleResults
      .map((rule) => {
        const weightPct = Math.round(rule.weight * 100);
        const tone = scoreTone(rule.score);
        const tooltip = PILLAR_TOOLTIPS[rule.rule_name] || rule.category;
        return `
          <button
            type="button"
            data-pillar-rule="${escapeHtml(rule.rule_name)}"
            title="${escapeHtml(tooltip)}"
            class="pillar-card-btn group rounded-xl border border-slate-200 bg-slate-50/80 p-3.5 text-left transition hover:border-indigo-500/50 hover:bg-indigo-50/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 dark:border-slate-800 dark:bg-slate-950/75 dark:hover:bg-slate-900"
          >
            <div class="flex items-center justify-between gap-2">
              <span class="text-[11px] font-semibold uppercase tracking-wider text-slate-700 group-hover:text-slate-900 dark:text-slate-300 dark:group-hover:text-white">${escapeHtml(rule.category)}</span>
              <span class="chip-neutral px-1.5 py-0 text-[10px]">${weightPct}%</span>
            </div>
            <div class="mt-2.5 flex items-baseline justify-between gap-2">
              <span class="font-mono text-2xl font-bold tone-${tone}">${rule.score.toFixed(1)}</span>
              <span class="text-[11px] text-slate-600 dark:text-slate-400">${rule.findings_count} finding(s)</span>
            </div>
            <div class="mt-2.5 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
              <div class="h-full rounded-full bar-${tone}" style="width: ${Math.max(0, Math.min(100, rule.score))}%"></div>
            </div>
          </button>
        `;
      })
      .join("");

    els.pillarCardsGrid.querySelectorAll(".pillar-card-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const ruleName = btn.getAttribute("data-pillar-rule");
        if (!ruleName) return;
        els.filterRule.value = ruleName;
        els.filterSeverity.value = "all";
        els.filterSearch.value = "";
        switchTab("findings");
      });
    });
  }

  function renderChart(ruleResults) {
    if (typeof window.Chart === "undefined" || state.pillarView === "cards") {
      return;
    }
    if (state.chartInstance) {
      state.chartInstance.destroy();
    }

    const labels = ruleResults.map((r) => r.category);
    const values = ruleResults.map((r) => r.score);
    const isRadar = state.pillarView === "radar";
    const dark = isDarkMode();
    const tickColor = dark ? "#94a3b8" : "#475569";
    const labelColor = dark ? "#e2e8f0" : "#0f172a";
    const gridColor = dark ? "rgba(148, 163, 184, 0.15)" : "rgba(100, 116, 139, 0.18)";
    const barColors = values.map((v) => {
      const tone = scoreTone(v);
      if (tone === "good") return dark ? "rgba(52, 211, 153, 0.75)" : "rgba(16, 185, 129, 0.85)";
      if (tone === "warn") return dark ? "rgba(251, 191, 36, 0.75)" : "rgba(245, 158, 11, 0.85)";
      return dark ? "rgba(251, 113, 133, 0.75)" : "rgba(244, 63, 94, 0.85)";
    });

    state.chartInstance = new window.Chart(els.chartCanvas.getContext("2d"), {
      type: isRadar ? "radar" : "bar",
      data: {
        labels,
        datasets: [
          {
            label: "OOP Score",
            data: values,
            backgroundColor: isRadar ? (dark ? "rgba(99, 102, 241, 0.25)" : "rgba(99, 102, 241, 0.2)") : barColors,
            borderColor: isRadar ? (dark ? "rgb(129, 140, 248)" : "rgb(79, 70, 229)") : barColors,
            borderWidth: isRadar ? 2 : 1,
            borderRadius: isRadar ? 0 : 6,
            pointBackgroundColor: dark ? "rgb(165, 180, 252)" : "rgb(79, 70, 229)",
          },
        ],
      },
      options: {
        indexAxis: isRadar ? "x" : "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
        },
        scales: isRadar
          ? {
              r: {
                min: 0,
                max: 100,
                ticks: { stepSize: 25, color: tickColor, backdropColor: "transparent" },
                grid: { color: gridColor },
                angleLines: { color: gridColor },
                pointLabels: { color: labelColor, font: { size: 11 } },
              },
            }
          : {
              x: {
                min: 0,
                max: 100,
                ticks: { color: tickColor },
                grid: { color: gridColor },
              },
              y: {
                ticks: { color: labelColor, font: { size: 11 } },
                grid: { display: false },
              },
            },
      },
    });
  }

  function setPillarView(view) {
    state.pillarView = view;
    const isCards = view === "cards";
    els.pillarViewCardsBtn.setAttribute("aria-pressed", String(isCards));
    els.pillarViewBarBtn.setAttribute("aria-pressed", String(view === "bar"));
    els.pillarViewRadarBtn.setAttribute("aria-pressed", String(view === "radar"));
    els.pillarCardsView.classList.toggle("hidden", !isCards);
    els.pillarChartView.classList.toggle("hidden", isCards);
    if (!isCards && state.report) {
      renderChart(state.report.score.rule_results);
    }
  }

  function renderHealthSummary(strengths, weaknesses) {
    const safeStrengths = strengths || [];
    const safeWeaknesses = weaknesses || [];

    els.strengthsBadge.textContent = String(safeStrengths.length);
    els.weaknessesBadge.textContent = String(safeWeaknesses.length);

    if (safeStrengths.length === 0) {
      els.strengthsList.innerHTML =
        '<li class="insight-item border-slate-200 text-slate-700 dark:border-slate-800 dark:text-slate-300">No pillar scored &ge; 75 yet. Resolve top refactoring wins above to build architectural strengths.</li>';
    } else {
      els.strengthsList.innerHTML = safeStrengths
        .map(
          (item) => `
            <li class="insight-item-good">
              <div class="flex items-start justify-between gap-3">
                <span class="font-semibold text-emerald-900 dark:text-emerald-200">${escapeHtml(item.title)}</span>
                <span class="chip-good shrink-0">${escapeHtml(item.metric_badge)}</span>
              </div>
              <p class="mt-1.5 leading-relaxed text-slate-700 dark:text-slate-300">${escapeHtml(item.detail)}</p>
            </li>
          `
        )
        .join("");
    }

    if (safeWeaknesses.length === 0) {
      els.weaknessesList.innerHTML =
        '<li class="insight-item-good text-emerald-800 dark:text-emerald-300">No major architectural weaknesses detected across evaluated OOP pillars.</li>';
    } else {
      els.weaknessesList.innerHTML = safeWeaknesses
        .map(
          (item) => `
            <li class="insight-item-bad">
              <div class="flex items-start justify-between gap-3">
                <span class="font-semibold text-rose-900 dark:text-rose-200">${escapeHtml(item.title)}</span>
                <span class="chip-bad shrink-0">${escapeHtml(item.metric_badge)}</span>
              </div>
              <p class="mt-1.5 leading-relaxed text-slate-700 dark:text-slate-300">${escapeHtml(item.detail)}</p>
            </li>
          `
        )
        .join("");
    }
  }

  function jumpToFindingIndex(idx) {
    if (Number.isNaN(idx) || idx < 0) return;
    const allFindings = (state.report && state.report.score && state.report.score.findings) || [];
    const targetFinding = allFindings[idx];
    if (targetFinding && targetFinding.file_path) {
      state.collapsedFiles.delete(targetFinding.file_path);
    }
    els.filterRule.value = "all";
    els.filterSeverity.value = "all";
    els.filterSearch.value = "";
    state.expandedFindings.add(idx);
    switchTab("findings");
    requestAnimationFrame(() => {
      const targetRow = document.getElementById(`finding-row-${idx}`);
      if (targetRow) {
        targetRow.scrollIntoView({
          behavior: prefersReducedMotion() ? "auto" : "smooth",
          block: "center",
        });
      }
    });
  }

  function renderTopWins(topWins, potentialGain) {
    const wins = topWins || [];
    if (wins.length === 0) {
      els.topWinsGainBadge.textContent = "All clear";
      els.topWinsGainBadge.className = "chip-good";
      els.topWinsHeadline.textContent = "Every evaluated OOP pillar meets target governance thresholds.";
      els.topWinsList.innerHTML = `
        <div class="flex items-center gap-3 rounded-lg border border-emerald-500/30 bg-white/80 px-4 py-3 text-xs text-emerald-800 dark:border-emerald-500/25 dark:bg-slate-950/75 dark:text-emerald-200">
          <svg class="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-300" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
            <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
          </svg>
          <span>No refactoring needed — no high-impact OOP violations were detected.</span>
        </div>
      `;
      return;
    }

    const gainText = Number(potentialGain || 0).toFixed(1);
    els.topWinsGainBadge.textContent = `+${gainText} pts potential`;
    els.topWinsGainBadge.className = "chip border-indigo-500/35 bg-indigo-500/15 text-indigo-800 dark:border-indigo-400/40 dark:bg-indigo-500/20 dark:text-indigo-200";
    els.topWinsHeadline.textContent =
      `Fixing these ${wins.length} high-impact issue(s) is estimated to raise your overall OOP score by +${gainText} points.`;

    const maxImpact = Math.max(...wins.map((w) => Number(w.estimated_impact || 0)), 0.1);
    const allFindings = state.report.score.findings || [];
    const indexByKey = new Map();
    allFindings.forEach((f, idx) => indexByKey.set(findingKey(f), idx));

    els.topWinsList.innerHTML = wins
      .map((win, rank) => {
        const shortFile = win.file_path.split("/").slice(-2).join("/");
        const idx = indexByKey.get(findingKey(win));
        const pct = Math.max(8, Math.round((Number(win.estimated_impact || 0) / maxImpact) * 100));
        return `
          <div class="flex flex-col gap-3 rounded-lg border border-indigo-500/30 bg-white px-4 py-3 dark:bg-slate-950/75 sm:flex-row sm:items-center sm:justify-between">
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-2">
                <span class="font-mono text-xs font-bold text-indigo-700 dark:text-indigo-300">#${rank + 1}</span>
                <span class="chip-good">+${win.estimated_impact.toFixed(1)} pts</span>
                <span class="font-mono text-xs text-slate-600 dark:text-slate-300">${escapeHtml(shortFile)}:${win.line_number}</span>
              </div>
              <p class="mt-1.5 text-xs text-slate-800 dark:text-slate-200">${escapeHtml(win.message)}</p>
              <div class="mt-2 h-1 w-full max-w-xs overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
                <div class="h-full rounded-full bg-indigo-500 dark:bg-indigo-400" style="width: ${pct}%"></div>
              </div>
            </div>
            <button
              type="button"
              data-jump-finding="${idx !== undefined ? idx : -1}"
              class="jump-to-fix-btn btn-ghost btn-sm shrink-0 border-indigo-500/40 text-indigo-700 hover:bg-indigo-50 dark:text-indigo-200 dark:hover:bg-indigo-600/30"
            >
              Jump to Fix
            </button>
          </div>
        `;
      })
      .join("");

    els.topWinsList.querySelectorAll(".jump-to-fix-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-jump-finding"));
        jumpToFindingIndex(idx);
      });
    });
  }

  function setArchView(view) {
    state.archView = view;
    els.archViewGraphBtn.setAttribute("aria-pressed", String(view === "graph"));
    els.archViewUmlBtn.setAttribute("aria-pressed", String(view === "uml"));
    els.archViewSourceBtn.setAttribute("aria-pressed", String(view === "source"));
    els.archGraphView.classList.toggle("hidden", view !== "graph");
    els.archUmlView.classList.toggle("hidden", view !== "uml");
    els.mermaidRaw.classList.toggle("hidden", view !== "source");
    if (view === "graph" && state.activeTab === "architecture") {
      requestAnimationFrame(() => mountOrResizeGraph());
    }
  }

  function applyUmlZoom() {
    const svg = els.mermaidView.querySelector("svg");
    if (!svg) return;
    svg.style.transformOrigin = "top left";
    svg.style.transform = `scale(${state.umlZoom})`;
  }

  async function renderMermaid(mermaidText) {
    els.mermaidRaw.textContent = state.report.graph.mermaid || mermaidText;
    if (typeof window.mermaid === "undefined") {
      els.mermaidView.innerHTML =
        '<p class="text-slate-600 dark:text-slate-300">Mermaid library unavailable. Switch to "Source" to inspect diagram syntax.</p>';
      return;
    }

    const dark = isDarkMode();
    const themeTag = dark ? "dark" : "light";
    if (state.mermaidTheme !== themeTag) {
      window.mermaid.initialize({
        startOnLoad: false,
        theme: "base",
        securityLevel: "strict",
        themeVariables: dark
          ? {
              darkMode: true,
              background: "#020617",
              primaryColor: "#0f172a",
              primaryTextColor: "#e2e8f0",
              primaryBorderColor: "#6366f1",
              lineColor: "#64748b",
              secondaryColor: "#1e293b",
              tertiaryColor: "#0f172a",
              fontFamily: "ui-sans-serif, system-ui, sans-serif",
            }
          : {
              darkMode: false,
              background: "#f8fafc",
              primaryColor: "#ffffff",
              primaryTextColor: "#0f172a",
              primaryBorderColor: "#4f46e5",
              lineColor: "#64748b",
              secondaryColor: "#e2e8f0",
              tertiaryColor: "#f1f5f9",
              fontFamily: "ui-sans-serif, system-ui, sans-serif",
            },
      });
      state.mermaidTheme = themeTag;
    }

    try {
      const renderId = `mermaid-svg-${Date.now()}`;
      const { svg } = await window.mermaid.render(renderId, mermaidText);
      els.mermaidView.innerHTML = svg;
      state.umlZoom = 1;
      applyUmlZoom();
    } catch (err) {
      els.mermaidView.innerHTML = `<p class="text-rose-700 dark:text-rose-300">Unable to render Mermaid SVG (${escapeHtml(err.message)}). Inspect raw Source instead.</p>`;
    }
  }

  function populateRuleFilter(ruleResults) {
    const current = els.filterRule.value;
    const options = ['<option value="all">All Rules</option>'].concat(
      ruleResults.map(
        (rule) => `<option value="${escapeHtml(rule.rule_name)}">${escapeHtml(rule.category)}</option>`
      )
    );
    els.filterRule.innerHTML = options.join("");
    if ([...els.filterRule.options].some((opt) => opt.value === current)) {
      els.filterRule.value = current;
    }
  }

  function severityChip(severity) {
    if (severity === "error") {
      return '<span class="chip-bad"><svg class="h-3 w-3" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd"/></svg>error</span>';
    }
    if (severity === "warning") {
      return '<span class="chip-warn"><svg class="h-3 w-3" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clip-rule="evenodd"/></svg>warning</span>';
    }
    return '<span class="chip-info"><svg class="h-3 w-3" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true"><path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd"/></svg>info</span>';
  }

  function highlightPython(code) {
    const tokenRegex =
      /(#[^\n]*)|(&quot;(?:\\.|[^&]|&(?!quot;))*?&quot;|&#39;(?:\\.|[^&]|&(?!#39;))*?&#39;)|(@[A-Za-z_][A-Za-z0-9_.]*)|\b(class|def|return|try|except|finally|raise|if|elif|else|for|while|in|import|from|as|with|pass|None|True|False|self|super|property|abstractmethod)\b/g;
    return escapeHtml(code || "").replace(tokenRegex, (match, comment, str, dec, kw) => {
      if (comment) return `<span class="text-slate-500 italic dark:text-slate-400">${comment}</span>`;
      if (str) return `<span class="text-amber-700 dark:text-amber-300">${str}</span>`;
      if (dec) return `<span class="text-sky-700 dark:text-sky-300">${dec}</span>`;
      if (kw) return `<span class="font-semibold text-indigo-700 dark:text-indigo-300">${kw}</span>`;
      return match;
    });
  }

  function sourceCacheKey(finding, fullFile) {
    return `${finding.file_path}|${finding.line_number}|${fullFile ? "full" : "ctx"}`;
  }

  async function fetchSourceContext(finding, { fullFile = false } = {}) {
    const key = sourceCacheKey(finding, fullFile);
    if (state.sourceCache.has(key)) {
      return state.sourceCache.get(key);
    }
    const params = new URLSearchParams({
      file_path: finding.file_path,
      line: String(finding.line_number || 1),
      context: "5",
      full_file: String(fullFile),
    });
    if (state.report && state.report.project && state.report.project.root_path) {
      params.set("root_path", state.report.project.root_path);
    }
    const response = await fetch(`/api/source-context?${params.toString()}`);
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || `Unable to load source (HTTP ${response.status})`);
    }
    state.sourceCache.set(key, data);
    return data;
  }

  function targetLineClasses(severity) {
    if (severity === "error") {
      return {
        row: "border-l-2 border-rose-500 bg-rose-500/15 dark:bg-rose-500/20",
        pill: "chip-bad",
        arrow: "text-rose-600 dark:text-rose-300",
      };
    }
    if (severity === "warning") {
      return {
        row: "border-l-2 border-amber-500 bg-amber-500/15 dark:bg-amber-500/20",
        pill: "chip-warn",
        arrow: "text-amber-600 dark:text-amber-300",
      };
    }
    return {
      row: "border-l-2 border-sky-500 bg-sky-500/15 dark:bg-sky-500/20",
      pill: "chip-info",
      arrow: "text-sky-600 dark:text-sky-300",
    };
  }

  function renderSourceCodePanel(item, idx, sourceData) {
    const isFull = state.fullFileSources.has(idx);
    const hl = targetLineClasses(item.severity);
    const linesHtml = (sourceData.lines || [])
      .map((line) => {
        const rowCls = line.is_target
          ? hl.row
          : "border-l-2 border-transparent hover:bg-slate-100/70 dark:hover:bg-slate-800/40";
        const marker = line.is_target
          ? `<span class="font-bold ${hl.arrow}" aria-label="Target line">&rarr;</span>`
          : '<span class="opacity-0" aria-hidden="true">&rarr;</span>';
        const badge = line.is_target
          ? `<span class="${hl.pill} ml-3 shrink-0 py-0 text-[10px]">&larr; change here</span>`
          : "";
        return `
          <div class="flex items-start px-3 py-0.5 font-mono text-xs leading-relaxed ${rowCls}" ${line.is_target ? 'data-target-line="true"' : ""}>
            <span class="mr-2 w-4 shrink-0 select-none text-center">${marker}</span>
            <span class="mr-4 w-10 shrink-0 select-none text-right text-slate-400 dark:text-slate-500">${line.line_number}</span>
            <code class="flex-1 whitespace-pre text-slate-900 dark:text-slate-100">${highlightPython(line.content)}</code>
            ${badge}
          </div>
        `;
      })
      .join("");

    const truncNote = sourceData.truncated
      ? `<p class="border-t border-slate-200 px-3 py-1.5 text-[11px] text-amber-700 dark:border-slate-800 dark:text-amber-300">Showing first ${sourceData.end_line} of ${sourceData.total_lines} lines.</p>`
      : "";

    return `
      <div class="overflow-hidden rounded-lg border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-100/80 px-3 py-2 dark:border-slate-800 dark:bg-slate-950/80">
          <div class="flex min-w-0 flex-wrap items-center gap-2">
            <span class="font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-600 dark:text-slate-400">Exact File</span>
            <code class="min-w-0 break-all font-mono text-xs font-medium text-slate-900 dark:text-slate-100">${escapeHtml(sourceData.file_path)}</code>
            <span class="${hl.pill}">Line ${sourceData.target_line} of ${sourceData.total_lines}</span>
          </div>
          <div class="flex flex-wrap items-center gap-1.5">
            <button type="button" data-copy-exact-path="${idx}" class="copy-exact-path-btn btn-ghost btn-sm py-0.5 text-[11px]">Copy Path:Line</button>
            <button type="button" data-copy-exact-line="${idx}" class="copy-exact-line-btn btn-ghost btn-sm py-0.5 text-[11px]">Copy Exact Line</button>
            <button type="button" data-toggle-fullfile="${idx}" class="toggle-fullfile-btn btn-ghost btn-sm py-0.5 text-[11px]">${isFull ? "Compact (±5)" : "Full File"}</button>
          </div>
        </div>
        <div class="max-h-96 overflow-auto py-1.5">${linesHtml || '<p class="px-3 py-2 text-xs text-slate-500">File is empty.</p>'}</div>
        ${truncNote}
      </div>
    `;
  }

  function bindSourcePanelButtons(container, item, idx, sourceData) {
    const copyPathBtn = container.querySelector(".copy-exact-path-btn");
    if (copyPathBtn) {
      copyPathBtn.addEventListener("click", () => {
        copyTextWithFeedback(copyPathBtn, `${sourceData.file_path}:${sourceData.target_line}`);
      });
    }
    const copyLineBtn = container.querySelector(".copy-exact-line-btn");
    if (copyLineBtn) {
      copyLineBtn.addEventListener("click", () => {
        copyTextWithFeedback(copyLineBtn, sourceData.exact_line_code || "");
      });
    }
    const fullFileBtn = container.querySelector(".toggle-fullfile-btn");
    if (fullFileBtn) {
      fullFileBtn.addEventListener("click", () => {
        if (state.fullFileSources.has(idx)) {
          state.fullFileSources.delete(idx);
        } else {
          state.fullFileSources.add(idx);
        }
        hydrateSourceContainer(container, item, idx);
      });
    }
  }

  async function hydrateSourceContainer(container, item, idx) {
    const isFull = state.fullFileSources.has(idx);
    try {
      const data = await fetchSourceContext(item, { fullFile: isFull });
      if (!document.body.contains(container)) return;
      container.innerHTML = renderSourceCodePanel(item, idx, data);
      bindSourcePanelButtons(container, item, idx, data);
      if (isFull) {
        const targetEl = container.querySelector('[data-target-line="true"]');
        if (targetEl) targetEl.scrollIntoView({ block: "nearest" });
      }
    } catch (err) {
      if (!document.body.contains(container)) return;
      container.innerHTML = `<p class="rounded-lg border border-rose-500/30 bg-rose-50 px-3 py-2 text-xs text-rose-800 dark:bg-rose-950/30 dark:text-rose-200">${escapeHtml(err.message || "Unable to load source file.")}</p>`;
    }
  }

  function renderFindingCard(item, idx) {
    const shortFile = item.file_path.split("/").slice(-2).join("/");
    const locationText = `${shortFile}:${item.line_number}`;
    const hasSnippets = Boolean(item.before_snippet || item.after_snippet);
    const isExpanded = state.expandedFindings.has(idx);
    const globalShowSource = Boolean(els.filterShowSource && els.filterShowSource.checked);
    const isSourceOpen = globalShowSource || state.expandedSources.has(idx);
    const isFull = state.fullFileSources.has(idx);
    const impactVal = Number(item.estimated_impact || 0);
    const impactBadge =
      impactVal > 0
        ? `<span class="chip-good">+${impactVal.toFixed(1)} pts</span>`
        : '<span class="chip-neutral">0.0 pts</span>';

    const sourcePanelId = `finding-source-${idx}`;
    const sourceBtn = `
      <button
        type="button"
        data-toggle-source="${idx}"
        aria-expanded="${String(isSourceOpen)}"
        aria-controls="${sourcePanelId}"
        class="toggle-source-btn btn-ghost btn-sm"
      >
        ${isSourceOpen ? "Hide Source" : "View Source"}
      </button>
    `;

    const drawerId = `finding-drawer-${idx}`;
    const toggleBtn = `
      <button
        type="button"
        data-toggle-fix="${idx}"
        aria-expanded="${String(isExpanded)}"
        aria-controls="${drawerId}"
        class="toggle-fix-btn btn-ghost btn-sm border-indigo-500/40 text-indigo-700 hover:bg-indigo-50 dark:text-indigo-200 dark:hover:bg-indigo-500/20"
      >
        ${isExpanded ? "Hide Fix" : hasSnippets ? "View Fix" : "Details"}
      </button>
    `;

    const cachedSource = isSourceOpen ? state.sourceCache.get(sourceCacheKey(item, isFull)) : null;
    const sourceHtml = isSourceOpen
      ? `
        <div id="${sourcePanelId}" data-source-idx="${idx}" class="finding-source-container mt-3">
          ${
            cachedSource
              ? renderSourceCodePanel(item, idx, cachedSource)
              : '<div class="rounded-lg border border-slate-200 bg-white p-3 dark:border-slate-800 dark:bg-slate-900"><div class="skeleton h-20 w-full"></div></div>'
          }
        </div>
      `
      : "";

    const drawerHtml = isExpanded
      ? `
        <div id="${drawerId}" class="mt-3 space-y-3 border-t border-slate-200 pt-3 dark:border-slate-800">
          <div class="rounded-lg border border-indigo-500/25 bg-indigo-50/70 px-3.5 py-2.5 text-xs text-slate-800 dark:bg-indigo-950/20 dark:text-slate-200">
            <span class="font-semibold text-indigo-700 dark:text-indigo-300">Recommendation:</span> ${escapeHtml(item.recommendation)}
          </div>
          ${
            hasSnippets
              ? `
            <div class="grid grid-cols-1 gap-3 lg:grid-cols-2">
              <div class="rounded-lg border border-rose-500/30 bg-slate-50 p-3 dark:bg-slate-900">
                <div class="mb-2 flex items-center justify-between">
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-wider text-rose-700 dark:text-rose-300">Before</span>
                  <button type="button" data-copy-before="${idx}" class="copy-before-btn btn-ghost btn-sm py-0.5 text-[11px]">Copy</button>
                </div>
                <pre class="overflow-x-auto font-mono text-xs leading-relaxed text-slate-800 dark:text-slate-200">${highlightPython(item.before_snippet || "")}</pre>
              </div>
              <div class="rounded-lg border border-emerald-500/30 bg-slate-50 p-3 dark:bg-slate-900">
                <div class="mb-2 flex items-center justify-between">
                  <span class="font-mono text-[11px] font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-300">After (Recommended)</span>
                  <button type="button" data-copy-after="${idx}" class="copy-after-btn btn-ghost btn-sm py-0.5 text-[11px]">Copy</button>
                </div>
                <pre class="overflow-x-auto font-mono text-xs leading-relaxed text-emerald-900 dark:text-emerald-100">${highlightPython(item.after_snippet || "")}</pre>
              </div>
            </div>
          `
              : ""
          }
        </div>
      `
      : "";

    return `
      <article id="finding-row-${idx}" class="rounded-xl border border-slate-200 bg-slate-50/80 p-4 transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-950/75 dark:hover:border-slate-700">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex flex-wrap items-center gap-2">
            ${severityChip(item.severity)}
            <span class="chip-neutral text-indigo-700 dark:text-indigo-200">${escapeHtml(item.rule_name)}</span>
            <button
              type="button"
              data-copy-loc="${escapeHtml(item.file_path)}:${item.line_number}"
              title="Copy ${escapeHtml(item.file_path)}:${item.line_number}"
              aria-label="Copy location ${escapeHtml(locationText)}"
              class="copy-loc-btn inline-flex items-center gap-1 rounded border border-slate-200 bg-white px-2 py-0.5 font-mono text-[11px] text-slate-700 hover:border-slate-400 hover:text-slate-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-slate-600 dark:hover:text-white"
            >
              ${escapeHtml(locationText)}
            </button>
          </div>
          <div class="flex flex-wrap items-center gap-2">
            ${impactBadge}
            ${sourceBtn}
            ${toggleBtn}
          </div>
        </div>
        <p class="mt-2.5 text-xs leading-relaxed text-slate-800 dark:text-slate-200">${escapeHtml(item.message)}</p>
        ${sourceHtml}
        ${drawerHtml}
      </article>
    `;
  }

  function renderFindingsList() {
    if (!state.report) return;
    const findings = state.report.score.findings || [];

    if (findings.length === 0) {
      els.findingsToolbar.classList.add("hidden");
      els.findingsZeroState.classList.remove("hidden");
      els.findingsZeroDetail.textContent = `No OOP issues detected across ${state.report.project.total_classes} classes.`;
      els.findingsListContainer.innerHTML = "";
      els.findingsCountLabel.textContent = "";
      return;
    }

    els.findingsToolbar.classList.remove("hidden");
    els.findingsZeroState.classList.add("hidden");

    const selectedRule = els.filterRule.value;
    const selectedSeverity = els.filterSeverity.value;
    const sortBy = els.filterSort ? els.filterSort.value : "impact";
    const groupByFile = Boolean(els.filterGroupFile && els.filterGroupFile.checked);
    const query = els.filterSearch.value.trim().toLowerCase();

    const indexed = findings.map((item, idx) => ({ item, idx }));
    const filtered = indexed.filter(({ item }) => {
      if (selectedRule !== "all" && item.rule_name !== selectedRule) return false;
      if (selectedSeverity !== "all" && item.severity !== selectedSeverity) return false;
      if (query) {
        const haystack = `${item.file_path} ${item.message} ${item.recommendation} ${item.rule_name}`.toLowerCase();
        if (!haystack.includes(query)) return false;
      }
      return true;
    });

    const sevOrder = { error: 0, warning: 1, info: 2 };
    filtered.sort((a, b) => {
      if (sortBy === "severity") {
        return (sevOrder[a.item.severity] ?? 3) - (sevOrder[b.item.severity] ?? 3) ||
          b.item.estimated_impact - a.item.estimated_impact;
      }
      if (sortBy === "file") {
        return a.item.file_path.localeCompare(b.item.file_path) ||
          a.item.line_number - b.item.line_number;
      }
      if (sortBy === "rule") {
        return a.item.rule_name.localeCompare(b.item.rule_name) ||
          b.item.estimated_impact - a.item.estimated_impact;
      }
      return (
        b.item.estimated_impact - a.item.estimated_impact ||
        (sevOrder[a.item.severity] ?? 3) - (sevOrder[b.item.severity] ?? 3)
      );
    });

    els.findingsCountLabel.textContent = `Showing ${filtered.length} of ${findings.length} findings`;

    if (filtered.length === 0) {
      els.findingsListContainer.innerHTML = `
        <div class="rounded-xl border border-slate-200 bg-slate-50 p-6 text-center text-xs text-slate-700 dark:border-slate-800 dark:bg-slate-950/75 dark:text-slate-300">
          <p>No findings match the current filters.</p>
          <button id="clear-findings-filters-btn" type="button" class="btn-ghost btn-sm mt-3">Clear Filters</button>
        </div>
      `;
      const clearBtn = document.getElementById("clear-findings-filters-btn");
      if (clearBtn) {
        clearBtn.addEventListener("click", () => {
          els.filterRule.value = "all";
          els.filterSeverity.value = "all";
          els.filterSearch.value = "";
          if (els.filterGroupFile) els.filterGroupFile.checked = false;
          renderFindingsList();
          syncUrlHash();
        });
      }
      return;
    }

    if (groupByFile) {
      const byFile = new Map();
      filtered.forEach((entry) => {
        const key = entry.item.file_path;
        if (!byFile.has(key)) byFile.set(key, []);
        byFile.get(key).push(entry);
      });
      els.findingsListContainer.innerHTML = [...byFile.entries()]
        .map(([filePath, entries]) => {
          const isCollapsed = state.collapsedFiles.has(filePath);
          const shortFile = filePath.split("/").slice(-3).join("/");
          return `
            <div class="rounded-xl border border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900/50">
              <button
                type="button"
                data-toggle-file="${escapeHtml(filePath)}"
                aria-expanded="${String(!isCollapsed)}"
                class="toggle-file-group-btn flex w-full items-center justify-between rounded-t-xl px-4 py-2.5 text-left text-xs font-medium text-slate-800 hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 dark:text-slate-200 dark:hover:bg-slate-800/50"
              >
                <span class="font-mono">${escapeHtml(shortFile)}</span>
                <span class="chip-neutral">${entries.length}</span>
              </button>
              <div class="${isCollapsed ? "hidden" : "space-y-3 border-t border-slate-200 p-3 dark:border-slate-800"}">
                ${entries.map(({ item, idx }) => renderFindingCard(item, idx)).join("")}
              </div>
            </div>
          `;
        })
        .join("");

      els.findingsListContainer.querySelectorAll(".toggle-file-group-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const fp = btn.getAttribute("data-toggle-file");
          if (state.collapsedFiles.has(fp)) {
            state.collapsedFiles.delete(fp);
          } else {
            state.collapsedFiles.add(fp);
          }
          renderFindingsList();
        });
      });
    } else {
      els.findingsListContainer.innerHTML = filtered
        .map(({ item, idx }) => renderFindingCard(item, idx))
        .join("");
    }

    els.findingsListContainer.querySelectorAll(".toggle-fix-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-toggle-fix"));
        if (state.expandedFindings.has(idx)) {
          state.expandedFindings.delete(idx);
        } else {
          state.expandedFindings.add(idx);
        }
        renderFindingsList();
      });
    });

    els.findingsListContainer.querySelectorAll(".toggle-source-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-toggle-source"));
        if (els.filterShowSource && els.filterShowSource.checked) {
          els.filterShowSource.checked = false;
          state.expandedSources.clear();
          syncUrlHash();
          renderFindingsList();
          return;
        }
        if (state.expandedSources.has(idx)) {
          state.expandedSources.delete(idx);
        } else {
          state.expandedSources.add(idx);
        }
        renderFindingsList();
      });
    });

    els.findingsListContainer.querySelectorAll(".finding-source-container").forEach((container) => {
      const idx = Number(container.getAttribute("data-source-idx"));
      const item = findings[idx];
      if (!item) return;
      const isFull = state.fullFileSources.has(idx);
      const cached = state.sourceCache.get(sourceCacheKey(item, isFull));
      if (cached) {
        bindSourcePanelButtons(container, item, idx, cached);
      } else {
        hydrateSourceContainer(container, item, idx);
      }
    });

    els.findingsListContainer.querySelectorAll(".copy-after-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-copy-after"));
        const target = findings[idx];
        if (target) copyTextWithFeedback(btn, target.after_snippet || "");
      });
    });

    els.findingsListContainer.querySelectorAll(".copy-before-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-copy-before"));
        const target = findings[idx];
        if (target) copyTextWithFeedback(btn, target.before_snippet || "");
      });
    });

    els.findingsListContainer.querySelectorAll(".copy-loc-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        copyTextWithFeedback(btn, btn.getAttribute("data-copy-loc") || "");
      });
    });
  }

  function downloadFile(filename, content, mimeType) {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  }

  function buildMarkdownSummary(report) {
    const { project, score } = report;
    const lines = [
      "# PyOOP-Auditor Report",
      "",
      `- **Audited Root:** \`${project.root_path}\``,
      `- **Overall Score:** ${score.overall_score.toFixed(2)} / 100 (Grade ${score.grade})`,
      `- **Files / Modules / Classes:** ${project.total_files} / ${project.parsed_modules} / ${project.total_classes}`,
      `- **Findings:** ${score.findings.length}`,
      "",
      "## OOP Pillars",
      "",
      "| Pillar | Score | Weight | Findings |",
      "| :--- | :---: | :---: | :---: |",
      ...score.rule_results.map(
        (r) => `| ${r.category} | ${r.score.toFixed(1)} | ${Math.round(r.weight * 100)}% | ${r.findings_count} |`
      ),
      "",
    ];

    if (score.strengths.length) {
      lines.push("## What's Good", "");
      score.strengths.forEach((s) => lines.push(`- **${s.title}** (${s.metric_badge}): ${s.detail}`));
      lines.push("");
    }
    if (score.weaknesses.length) {
      lines.push("## What's Bad", "");
      score.weaknesses.forEach((w) => lines.push(`- **${w.title}** (${w.metric_badge}): ${w.detail}`));
      lines.push("");
    }
    if (score.findings.length) {
      lines.push("## Findings", "");
      score.findings.forEach((f) =>
        lines.push(`- **[${f.severity.toUpperCase()}]** \`${f.file_path}:${f.line_number}\` (${f.rule_name}, +${f.estimated_impact.toFixed(1)} pts): ${f.message}`)
      );
    }
    return lines.join("\n");
  }

  async function renderReport(report) {
    state.report = report;
    state.expandedFindings.clear();
    state.expandedSources.clear();
    state.fullFileSources.clear();
    state.sourceCache.clear();
    state.collapsedFiles.clear();
    state.graphMountedForReport = false;
    if (window.ClassGraph && typeof window.ClassGraph.destroy === "function") {
      window.ClassGraph.destroy();
    }

    const { project, score, graph, parse_errors: parseErrors } = report;

    els.emptyState.classList.add("hidden");
    els.resultsContainer.classList.remove("hidden");
    els.tabsNav.classList.remove("hidden");
    els.exportMenuBtn.disabled = false;

    els.tabClassesBadge.textContent = String(project.total_classes);
    els.tabFindingsBadge.textContent = String(score.findings.length);
    els.tabFindingsBadge.className = score.findings.length > 0 ? "chip-warn" : "chip-good";

    animateScoreGauge(score.overall_score, score.grade);

    els.statFiles.textContent = project.total_files;
    els.statModules.textContent = project.parsed_modules;
    els.statClasses.textContent = project.total_classes;
    els.statFindings.textContent = score.findings.length;
    els.auditedRoot.textContent = project.root_path;
    els.auditedRoot.title = project.root_path;

    renderParseErrors(parseErrors);
    renderPillarCards(score.rule_results);
    renderHealthSummary(score.strengths, score.weaknesses);
    renderTopWins(score.top_wins, score.potential_score_gain);
    populateRuleFilter(score.rule_results);
    renderFindingsList();
    if (state.pillarView !== "cards") {
      renderChart(score.rule_results);
    }

    await renderMermaid(graph.mermaid_public || graph.mermaid);

    if (window.location.hash) {
      applyHashRoute(window.location.hash);
    } else {
      switchTab("overview");
    }

    announce(
      `Audit complete. Overall score ${score.overall_score.toFixed(1)}, grade ${score.grade}, ${score.findings.length} findings.`
    );
  }

  async function executeAudit(endpoint, options = {}) {
    clearStatus();
    setPathError("");
    setLoading(true);
    announce("Running static OOP audit.");
    try {
      const response = await fetch(endpoint, options);
      const data = await response.json();
      if (!response.ok) {
        const errMessage = data.detail || `Request failed with HTTP ${response.status}`;
        if (response.status === 400) {
          setPathError(errMessage);
          els.emptyState.classList.toggle("hidden", Boolean(state.report));
          els.resultsContainer.classList.toggle("hidden", !state.report);
          announce(`Audit error: ${errMessage}`);
          return;
        }
        throw new Error(errMessage);
      }
      saveRecentPath(data.project.root_path);
      els.pathInput.title = data.project.root_path;
      await renderReport(data);
    } catch (err) {
      els.emptyState.classList.toggle("hidden", Boolean(state.report));
      els.resultsContainer.classList.toggle("hidden", !state.report);
      showStatus(err.message || "Audit request failed.", "error");
      announce(`Audit failed: ${err.message || "Unknown error"}`);
    } finally {
      setLoading(false);
    }
  }

  // Event bindings
  syncThemeButton();
  renderRecentPaths();

  if (els.themeToggleBtn) {
    els.themeToggleBtn.addEventListener("click", () => {
      applyTheme(isDarkMode() ? "light" : "dark");
    });
  }

  els.form.addEventListener("submit", (event) => {
    event.preventDefault();
    const projectPath = els.pathInput.value.trim();
    if (!projectPath) {
      setPathError("Please enter a local Python directory path.");
      els.pathInput.focus();
      return;
    }
    executeAudit("/api/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ project_path: projectPath }),
    });
  });

  els.pathInput.addEventListener("input", () => {
    setPathError("");
    els.pathInput.title = els.pathInput.value;
  });

  els.selfAuditBtn.addEventListener("click", () => {
    executeAudit("/api/self-audit");
  });

  if (els.homeSelfAuditBtn) {
    els.homeSelfAuditBtn.addEventListener("click", () => {
      executeAudit("/api/self-audit");
    });
  }

  function applySelectedFolder(selectedPath, autoRun) {
    if (!selectedPath) return;
    els.pathInput.value = selectedPath;
    els.pathInput.title = selectedPath;
    setPathError("");
    announce(`Selected folder ${selectedPath}`);
    if (autoRun) {
      executeAudit("/api/audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ project_path: selectedPath }),
      });
    } else {
      els.runBtn.focus();
    }
  }

  function closeFolderModal() {
    if (!els.folderModal) return;
    els.folderModal.classList.add("hidden");
  }

  async function loadModalDirectory(dirPath) {
    if (!els.folderModalList) return;
    els.folderModalError.classList.add("hidden");
    els.folderModalError.textContent = "";
    els.folderModalList.innerHTML = '<p class="p-4 text-center text-xs text-slate-500 dark:text-slate-400">Loading folders...</p>';

    try {
      const query = dirPath ? `?path=${encodeURIComponent(dirPath)}` : "";
      const response = await fetch(`/api/directories${query}`);
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `Unable to list directory (HTTP ${response.status})`);
      }

      state.modalCurrentPath = data.current_path;
      state.modalParentPath = data.parent_path;
      state.modalHomePath = data.home_path;

      els.folderModalCurrentPath.textContent = data.current_path;
      els.folderModalCurrentPath.title = data.current_path;
      els.folderModalPyBadge.textContent = `${data.python_files_count} .py`;
      els.folderModalPyBadge.className = data.python_files_count > 0 ? "chip-good shrink-0" : "chip-neutral shrink-0";
      els.folderModalUpBtn.disabled = !data.parent_path;

      const dirs = data.directories || [];
      if (dirs.length === 0) {
        els.folderModalList.innerHTML = '<p class="p-4 text-center text-xs text-slate-500 dark:text-slate-400">No subdirectories in this folder.</p>';
        return;
      }

      els.folderModalList.innerHTML = dirs
        .map(
          (dir) => `
            <button
              type="button"
              data-dir-path="${escapeHtml(dir.path)}"
              class="modal-dir-item flex w-full items-center justify-between gap-2 rounded-lg px-3 py-2 text-left text-xs text-slate-800 transition hover:bg-slate-200/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 dark:text-slate-200 dark:hover:bg-slate-800/80"
            >
              <span class="flex min-w-0 items-center gap-2">
                <svg class="h-4 w-4 shrink-0 text-indigo-600 dark:text-indigo-300" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
                  <path d="M2 6a2 2 0 012-2h5l2 2h5a2 2 0 012 2v6a2 2 0 01-2 2H4a2 2 0 01-2-2V6z" />
                </svg>
                <span class="truncate font-mono">${escapeHtml(dir.name)}</span>
              </span>
              ${dir.has_python ? '<span class="chip-good shrink-0 text-[10px]">Python</span>' : ""}
            </button>
          `
        )
        .join("");

      els.folderModalList.querySelectorAll(".modal-dir-item").forEach((btn) => {
        btn.addEventListener("click", () => {
          const nextPath = btn.getAttribute("data-dir-path");
          if (nextPath) loadModalDirectory(nextPath);
        });
      });
    } catch (err) {
      els.folderModalError.textContent = err.message || "Unable to browse directory.";
      els.folderModalError.classList.remove("hidden");
      els.folderModalList.innerHTML = "";
    }
  }

  function openFolderModal({ autoRun = true } = {}) {
    if (!els.folderModal) return;
    state.modalAutoRun = autoRun;
    els.folderModal.classList.remove("hidden");
    const seedPath = els.pathInput.value.trim() || undefined;
    loadModalDirectory(seedPath).then(() => {
      if (els.folderModalError && !els.folderModalError.classList.contains("hidden")) {
        loadModalDirectory(undefined);
      }
    });
    if (els.folderModalSelectBtn) els.folderModalSelectBtn.focus();
  }

  async function openNativeOrFallbackPicker({ autoRun = true } = {}) {
    const browseButtons = [els.headerBrowseBtn, els.homeBrowseBtn].filter(Boolean);
    browseButtons.forEach((btn) => {
      btn.disabled = true;
    });
    if (els.homeBrowseLabel) els.homeBrowseLabel.textContent = "Opening File Manager…";
    announce("Opening file manager to select a folder.");

    try {
      const response = await fetch("/api/pick-directory", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ initial_dir: els.pathInput.value.trim() || null }),
      });
      const data = await response.json();
      if (!response.ok) {
        openFolderModal({ autoRun });
        return;
      }
      if (data.path) {
        applySelectedFolder(data.path, autoRun);
      } else if (data.fallback_required) {
        openFolderModal({ autoRun });
      }
    } catch {
      openFolderModal({ autoRun });
    } finally {
      browseButtons.forEach((btn) => {
        btn.disabled = false;
      });
      if (els.homeBrowseLabel) els.homeBrowseLabel.textContent = "Select Folder…";
    }
  }

  if (els.homeBrowseBtn) {
    els.homeBrowseBtn.addEventListener("click", () => {
      openNativeOrFallbackPicker({ autoRun: true });
    });
  }
  if (els.homeInAppBrowseBtn) {
    els.homeInAppBrowseBtn.addEventListener("click", () => {
      openFolderModal({ autoRun: true });
    });
  }
  if (els.headerBrowseBtn) {
    els.headerBrowseBtn.addEventListener("click", () => {
      openNativeOrFallbackPicker({ autoRun: false });
    });
  }
  if (els.folderModalCloseBtn) els.folderModalCloseBtn.addEventListener("click", closeFolderModal);
  if (els.folderModalCancelBtn) els.folderModalCancelBtn.addEventListener("click", closeFolderModal);
  if (els.folderModalUpBtn) {
    els.folderModalUpBtn.addEventListener("click", () => {
      if (state.modalParentPath) loadModalDirectory(state.modalParentPath);
    });
  }
  if (els.folderModalHomeBtn) {
    els.folderModalHomeBtn.addEventListener("click", () => {
      loadModalDirectory(state.modalHomePath || undefined);
    });
  }
  if (els.folderModalSelectBtn) {
    els.folderModalSelectBtn.addEventListener("click", () => {
      const chosen = state.modalCurrentPath;
      closeFolderModal();
      applySelectedFolder(chosen, state.modalAutoRun);
    });
  }
  if (els.folderModal) {
    els.folderModal.addEventListener("click", (event) => {
      if (event.target === els.folderModal) {
        closeFolderModal();
      }
    });
  }

  els.copyRootBtn.addEventListener("click", () => {
    if (state.report) {
      copyTextWithFeedback(els.copyRootBtn, state.report.project.root_path);
    }
  });

  els.toggleParseBtn.addEventListener("click", () => {
    const isHidden = els.parseDetails.classList.toggle("hidden");
    els.toggleParseBtn.setAttribute("aria-expanded", String(!isHidden));
    els.parseChevron.textContent = isHidden ? "[Show details]" : "[Hide details]";
  });

  // Tab bar clicks and keyboard arrow navigation
  els.tabButtons.forEach((btn, index) => {
    btn.addEventListener("click", () => {
      switchTab(btn.getAttribute("data-tab"));
    });
    btn.addEventListener("keydown", (event) => {
      let nextIndex = null;
      if (event.key === "ArrowRight") nextIndex = (index + 1) % els.tabButtons.length;
      if (event.key === "ArrowLeft") nextIndex = (index - 1 + els.tabButtons.length) % els.tabButtons.length;
      if (event.key === "Home") nextIndex = 0;
      if (event.key === "End") nextIndex = els.tabButtons.length - 1;
      if (nextIndex !== null) {
        event.preventDefault();
        const nextBtn = els.tabButtons[nextIndex];
        nextBtn.focus();
        switchTab(nextBtn.getAttribute("data-tab"));
      }
    });
  });

  window.addEventListener("hashchange", () => {
    if (state.report) {
      applyHashRoute(window.location.hash);
    }
  });

  // Pillar view switcher
  els.pillarViewCardsBtn.addEventListener("click", () => setPillarView("cards"));
  els.pillarViewBarBtn.addEventListener("click", () => setPillarView("bar"));
  els.pillarViewRadarBtn.addEventListener("click", () => setPillarView("radar"));

  // Architecture view switcher & UML zoom
  els.archViewGraphBtn.addEventListener("click", () => setArchView("graph"));
  els.archViewUmlBtn.addEventListener("click", () => setArchView("uml"));
  els.archViewSourceBtn.addEventListener("click", () => setArchView("source"));

  els.umlZoomInBtn.addEventListener("click", () => {
    state.umlZoom = Math.min(2.5, +(state.umlZoom + 0.2).toFixed(2));
    applyUmlZoom();
  });
  els.umlZoomOutBtn.addEventListener("click", () => {
    state.umlZoom = Math.max(0.4, +(state.umlZoom - 0.2).toFixed(2));
    applyUmlZoom();
  });
  els.umlZoomResetBtn.addEventListener("click", () => {
    state.umlZoom = 1;
    applyUmlZoom();
  });

  // Mouse drag-to-pan for zoomed Mermaid UML diagram
  (() => {
    let isPanning = false;
    let startX = 0;
    let startY = 0;
    let origLeft = 0;
    let origTop = 0;

    els.mermaidView.addEventListener("mousedown", (event) => {
      if (event.button !== 0) return;
      isPanning = true;
      startX = event.clientX;
      startY = event.clientY;
      origLeft = els.mermaidView.scrollLeft;
      origTop = els.mermaidView.scrollTop;
      els.mermaidView.classList.add("cursor-grabbing");
      els.mermaidView.classList.remove("cursor-grab");
    });

    window.addEventListener("mousemove", (event) => {
      if (!isPanning) return;
      els.mermaidView.scrollLeft = origLeft - (event.clientX - startX);
      els.mermaidView.scrollTop = origTop - (event.clientY - startY);
    });

    window.addEventListener("mouseup", () => {
      if (!isPanning) return;
      isPanning = false;
      els.mermaidView.classList.remove("cursor-grabbing");
      els.mermaidView.classList.add("cursor-grab");
    });
  })();

  els.copyMermaidBtn.addEventListener("click", () => {
    if (state.report) {
      copyTextWithFeedback(els.copyMermaidBtn, state.report.graph.mermaid);
    }
  });

  if (els.archFullscreenBtn) {
    els.archFullscreenBtn.addEventListener("click", toggleArchFullscreen);
  }
  document.addEventListener("fullscreenchange", syncArchFullscreenUi);

  if (els.toggleInspectorBtn && els.inspectorPanel) {
    els.toggleInspectorBtn.addEventListener("click", () => {
      state.inspectorVisible = !state.inspectorVisible;
      els.inspectorPanel.classList.toggle("hidden", !state.inspectorVisible);
      els.toggleInspectorBtn.setAttribute("aria-pressed", String(state.inspectorVisible));
      els.toggleInspectorBtn.textContent = state.inspectorVisible ? "Hide Inspector" : "Show Inspector";
      requestAnimationFrame(() => {
        if (window.ClassGraph && state.graphMountedForReport && typeof window.ClassGraph.resize === "function") {
          window.ClassGraph.resize();
        }
      });
    });
  }

  // Export dropdown
  function closeExportDropdown() {
    els.exportDropdown.classList.add("hidden");
    els.exportMenuBtn.setAttribute("aria-expanded", "false");
  }

  els.exportMenuBtn.addEventListener("click", () => {
    const isHidden = els.exportDropdown.classList.toggle("hidden");
    els.exportMenuBtn.setAttribute("aria-expanded", String(!isHidden));
  });

  document.addEventListener("click", (event) => {
    if (!els.exportMenuBtn.contains(event.target) && !els.exportDropdown.contains(event.target)) {
      closeExportDropdown();
    }
  });

  els.exportJsonBtn.addEventListener("click", () => {
    if (!state.report) return;
    downloadFile("pyoop-audit-report.json", JSON.stringify(state.report, null, 2), "application/json");
    closeExportDropdown();
  });

  els.exportMdBtn.addEventListener("click", () => {
    if (!state.report) return;
    downloadFile("pyoop-audit-summary.md", buildMarkdownSummary(state.report), "text/markdown");
    closeExportDropdown();
  });

  els.exportMmdBtn.addEventListener("click", () => {
    if (!state.report) return;
    downloadFile("pyoop-class-hierarchy.mmd", state.report.graph.mermaid, "text/plain");
    closeExportDropdown();
  });

  els.exportPngBtn.addEventListener("click", () => {
    closeExportDropdown();
    if (window.ClassGraph && typeof window.ClassGraph.exportPng === "function" && state.graphMountedForReport) {
      window.ClassGraph.exportPng();
    } else {
      switchTab("architecture");
      setArchView("graph");
      requestAnimationFrame(() => {
        if (window.ClassGraph && typeof window.ClassGraph.exportPng === "function") {
          setTimeout(() => window.ClassGraph.exportPng(), 250);
        }
      });
    }
  });

  // Findings filters
  [els.filterRule, els.filterSeverity, els.filterSort, els.filterGroupFile, els.filterShowSource].forEach((control) => {
    if (!control) return;
    control.addEventListener("change", () => {
      renderFindingsList();
      syncUrlHash();
    });
  });

  els.filterSearch.addEventListener("input", () => {
    renderFindingsList();
    syncUrlHash();
  });

  // Global keyboard shortcuts
  document.addEventListener("keydown", (event) => {
    const tag = (event.target && event.target.tagName) || "";
    const isTyping = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";
    if (event.key === "/" && !isTyping && !event.metaKey && !event.ctrlKey) {
      event.preventDefault();
      els.pathInput.focus();
      els.pathInput.select();
    } else if (
      event.key === "F" &&
      event.shiftKey &&
      !isTyping &&
      !event.metaKey &&
      !event.ctrlKey &&
      state.activeTab === "architecture" &&
      state.report
    ) {
      event.preventDefault();
      toggleArchFullscreen();
    } else if (event.key === "Escape") {
      closeExportDropdown();
      closeFolderModal();
      if (state.archCssFullscreen) {
        exitArchFullscreen();
      }
    }
  });
})();
