(() => {
  "use strict";

  const state = {
    report: null,
    chartInstance: null,
    chartType: "radar",
    showRawMermaid: false,
    mermaidInitialized: false,
    expandedFindings: new Set(),
  };

  const els = {
    form: document.getElementById("audit-form"),
    pathInput: document.getElementById("project-path-input"),
    runBtn: document.getElementById("run-audit-btn"),
    selfAuditBtn: document.getElementById("self-audit-btn"),
    statusBanner: document.getElementById("status-banner"),
    parseBanner: document.getElementById("parse-errors-banner"),
    toggleParseBtn: document.getElementById("toggle-parse-errors-btn"),
    parseSummary: document.getElementById("parse-errors-summary"),
    parseChevron: document.getElementById("parse-errors-chevron"),
    parseDetails: document.getElementById("parse-errors-details"),
    parseList: document.getElementById("parse-errors-list"),
    emptyState: document.getElementById("empty-state"),
    resultsContainer: document.getElementById("results-container"),
    overallScore: document.getElementById("overall-score-value"),
    overallGrade: document.getElementById("overall-grade-badge"),
    statFiles: document.getElementById("stat-files"),
    statModules: document.getElementById("stat-modules"),
    statClasses: document.getElementById("stat-classes"),
    statFindings: document.getElementById("stat-findings"),
    auditedRoot: document.getElementById("audited-root-label"),
    pillarGrid: document.getElementById("pillar-cards-grid"),
    strengthsList: document.getElementById("strengths-list"),
    weaknessesList: document.getElementById("weaknesses-list"),
    strengthsBadge: document.getElementById("strengths-count-badge"),
    weaknessesBadge: document.getElementById("weaknesses-count-badge"),
    topWinsSection: document.getElementById("top-wins-section"),
    topWinsHeadline: document.getElementById("top-wins-headline"),
    topWinsGainBadge: document.getElementById("top-wins-gain-badge"),
    topWinsList: document.getElementById("top-wins-list"),
    chartCanvas: document.getElementById("pillars-chart"),
    radarBtn: document.getElementById("chart-radar-btn"),
    barBtn: document.getElementById("chart-bar-btn"),
    mermaidView: document.getElementById("mermaid-diagram-view"),
    mermaidRaw: document.getElementById("mermaid-raw-view"),
    toggleMermaidBtn: document.getElementById("toggle-mermaid-source-btn"),
    copyMermaidBtn: document.getElementById("copy-mermaid-btn"),
    filterRule: document.getElementById("filter-rule"),
    filterSeverity: document.getElementById("filter-severity"),
    filterSearch: document.getElementById("filter-search"),
    findingsBody: document.getElementById("findings-table-body"),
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

  function scoreColorClass(score) {
    if (score >= 85) return "text-emerald-300";
    if (score >= 70) return "text-amber-300";
    return "text-rose-400";
  }

  function gradeRingClasses(grade) {
    if (grade === "A" || grade === "B") {
      return "score-ring h-14 w-14 border-emerald-500/50 bg-emerald-500/10 text-2xl text-emerald-300";
    }
    if (grade === "C") {
      return "score-ring h-14 w-14 border-amber-500/50 bg-amber-500/10 text-2xl text-amber-300";
    }
    return "score-ring h-14 w-14 border-rose-500/50 bg-rose-500/10 text-2xl text-rose-300";
  }

  function severityBadge(severity) {
    if (severity === "error") {
      return '<span class="inline-flex rounded-full border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 font-mono text-[11px] font-medium text-rose-300">error</span>';
    }
    if (severity === "warning") {
      return '<span class="inline-flex rounded-full border border-amber-500/40 bg-amber-500/15 px-2 py-0.5 font-mono text-[11px] font-medium text-amber-300">warning</span>';
    }
    return '<span class="inline-flex rounded-full border border-sky-500/40 bg-sky-500/15 px-2 py-0.5 font-mono text-[11px] font-medium text-sky-300">info</span>';
  }

  function findingKey(finding) {
    return `${finding.rule_name}|${finding.file_path}|${finding.line_number}|${finding.message}`;
  }

  function showStatus(message, kind = "info") {
    els.statusBanner.textContent = message;
    els.statusBanner.className = "rounded-lg border px-4 py-3 text-sm";
    if (kind === "error") {
      els.statusBanner.classList.add("border-rose-500/40", "bg-rose-950/40", "text-rose-200");
    } else {
      els.statusBanner.classList.add("border-indigo-500/40", "bg-indigo-950/40", "text-indigo-200");
    }
  }

  function clearStatus() {
    els.statusBanner.className = "hidden rounded-lg border px-4 py-3 text-sm";
    els.statusBanner.textContent = "";
  }

  function setLoading(isLoading) {
    els.runBtn.disabled = isLoading;
    els.selfAuditBtn.disabled = isLoading;
    els.runBtn.textContent = isLoading ? "Auditing..." : "Run Audit";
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
        return `<li><span class="text-amber-300">${escapeHtml(err.file_path)}${escapeHtml(line)}</span> — ${escapeHtml(err.reason)}</li>`;
      })
      .join("");
  }

  function renderPillarCards(ruleResults) {
    els.pillarGrid.innerHTML = ruleResults
      .map((rule) => {
        const weightPct = Math.round(rule.weight * 100);
        const colorCls = scoreColorClass(rule.score);
        return `
          <article class="panel-card p-4">
            <div class="flex items-center justify-between gap-2">
              <h3 class="text-xs font-semibold uppercase tracking-wider text-slate-400">${escapeHtml(rule.category)}</h3>
              <span class="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[11px] text-slate-300">${weightPct}%</span>
            </div>
            <div class="mt-3 flex items-baseline justify-between">
              <span class="font-mono text-2xl font-bold ${colorCls}">${rule.score.toFixed(1)}</span>
              <span class="text-xs text-slate-400">${rule.findings_count} finding(s)</span>
            </div>
            <div class="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
              <div class="h-full rounded-full bg-indigo-500" style="width: ${Math.max(0, Math.min(100, rule.score))}%"></div>
            </div>
          </article>
        `;
      })
      .join("");
  }

  function renderHealthSummary(strengths, weaknesses) {
    const safeStrengths = strengths || [];
    const safeWeaknesses = weaknesses || [];

    els.strengthsBadge.textContent = String(safeStrengths.length);
    els.weaknessesBadge.textContent = String(safeWeaknesses.length);

    if (safeStrengths.length === 0) {
      els.strengthsList.innerHTML =
        '<li class="rounded-lg border border-slate-800 bg-slate-950/60 p-3 text-slate-400">No pillar scored >= 75 yet. Resolve top refactoring wins below to build architectural strengths.</li>';
    } else {
      els.strengthsList.innerHTML = safeStrengths
        .map(
          (item) => `
            <li class="rounded-lg border border-emerald-500/20 bg-slate-950/70 p-3">
              <div class="flex items-center justify-between gap-2">
                <span class="font-semibold text-emerald-200">${escapeHtml(item.title)}</span>
                <span class="shrink-0 rounded-full border border-emerald-500/30 bg-emerald-500/15 px-2 py-0.5 font-mono text-[11px] text-emerald-300">${escapeHtml(item.metric_badge)}</span>
              </div>
              <p class="mt-1 text-slate-300">${escapeHtml(item.detail)}</p>
            </li>
          `
        )
        .join("");
    }

    if (safeWeaknesses.length === 0) {
      els.weaknessesList.innerHTML =
        '<li class="rounded-lg border border-emerald-500/20 bg-slate-950/60 p-3 text-emerald-300">No major architectural weaknesses detected across evaluated OOP pillars.</li>';
    } else {
      els.weaknessesList.innerHTML = safeWeaknesses
        .map(
          (item) => `
            <li class="rounded-lg border border-rose-500/20 bg-slate-950/70 p-3">
              <div class="flex items-center justify-between gap-2">
                <span class="font-semibold text-rose-200">${escapeHtml(item.title)}</span>
                <span class="shrink-0 rounded-full border border-rose-500/30 bg-rose-500/15 px-2 py-0.5 font-mono text-[11px] text-rose-300">${escapeHtml(item.metric_badge)}</span>
              </div>
              <p class="mt-1 text-slate-300">${escapeHtml(item.detail)}</p>
            </li>
          `
        )
        .join("");
    }
  }

  function renderTopWins(topWins, potentialGain) {
    const wins = topWins || [];
    if (wins.length === 0) {
      els.topWinsSection.classList.add("hidden");
      els.topWinsList.innerHTML = "";
      return;
    }

    els.topWinsSection.classList.remove("hidden");
    const gainText = Number(potentialGain || 0).toFixed(1);
    els.topWinsGainBadge.textContent = `+${gainText} pts potential`;
    els.topWinsHeadline.textContent =
      `Fixing these ${wins.length} high-impact issue(s) is estimated to raise your overall OOP score by +${gainText} points.`;

    const allFindings = state.report.score.findings || [];
    const indexByKey = new Map();
    allFindings.forEach((f, idx) => indexByKey.set(findingKey(f), idx));

    els.topWinsList.innerHTML = wins
      .map((win, rank) => {
        const shortFile = win.file_path.split("/").slice(-2).join("/");
        const idx = indexByKey.get(findingKey(win));
        return `
          <div class="flex flex-col gap-2 rounded-lg border border-indigo-500/30 bg-slate-950/75 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
            <div class="min-w-0 flex-1">
              <div class="flex flex-wrap items-center gap-2">
                <span class="font-mono text-xs font-bold text-indigo-300">#${rank + 1}</span>
                <span class="rounded-full border border-emerald-500/40 bg-emerald-500/15 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-300">+${win.estimated_impact.toFixed(1)} pts</span>
                <span class="font-mono text-xs text-slate-400">${escapeHtml(shortFile)}:${win.line_number}</span>
              </div>
              <p class="mt-1 text-xs text-slate-200">${escapeHtml(win.message)}</p>
            </div>
            <button
              type="button"
              data-jump-finding="${idx !== undefined ? idx : -1}"
              class="jump-to-fix-btn shrink-0 rounded-lg border border-indigo-500/40 bg-indigo-600/20 px-3 py-1.5 text-xs font-medium text-indigo-200 transition hover:bg-indigo-600/40"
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
        if (Number.isNaN(idx) || idx < 0) return;
        els.filterRule.value = "all";
        els.filterSeverity.value = "all";
        els.filterSearch.value = "";
        state.expandedFindings.add(idx);
        renderFindingsTable();
        const targetRow = document.getElementById(`finding-row-${idx}`);
        if (targetRow) {
          targetRow.scrollIntoView({ behavior: "smooth", block: "center" });
        }
      });
    });
  }

  function renderChart(ruleResults) {
    if (typeof window.Chart === "undefined") {
      return;
    }
    if (state.chartInstance) {
      state.chartInstance.destroy();
    }

    const labels = ruleResults.map((r) => r.category);
    const values = ruleResults.map((r) => r.score);
    const isRadar = state.chartType === "radar";

    state.chartInstance = new window.Chart(els.chartCanvas.getContext("2d"), {
      type: state.chartType,
      data: {
        labels,
        datasets: [
          {
            label: "OOP Score",
            data: values,
            backgroundColor: isRadar ? "rgba(99, 102, 241, 0.25)" : "rgba(99, 102, 241, 0.7)",
            borderColor: "rgb(129, 140, 248)",
            borderWidth: 2,
            pointBackgroundColor: "rgb(165, 180, 252)",
          },
        ],
      },
      options: {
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
                ticks: { stepSize: 25, color: "#94a3b8", backdropColor: "transparent" },
                grid: { color: "rgba(148, 163, 184, 0.15)" },
                angleLines: { color: "rgba(148, 163, 184, 0.15)" },
                pointLabels: { color: "#e2e8f0", font: { size: 11 } },
              },
            }
          : {
              y: {
                min: 0,
                max: 100,
                ticks: { color: "#94a3b8" },
                grid: { color: "rgba(148, 163, 184, 0.12)" },
              },
              x: {
                ticks: { color: "#e2e8f0" },
                grid: { display: false },
              },
            },
      },
    });
  }

  async function renderMermaid(mermaidText) {
    els.mermaidRaw.textContent = mermaidText;
    if (typeof window.mermaid === "undefined") {
      els.mermaidView.innerHTML =
        '<p class="text-slate-400">Mermaid library unavailable offline. Toggle "View Raw Mermaid" to inspect diagram source.</p>';
      return;
    }

    if (!state.mermaidInitialized) {
      window.mermaid.initialize({
        startOnLoad: false,
        theme: "dark",
        securityLevel: "strict",
      });
      state.mermaidInitialized = true;
    }

    try {
      const renderId = `mermaid-svg-${Date.now()}`;
      const { svg } = await window.mermaid.render(renderId, mermaidText);
      els.mermaidView.innerHTML = svg;
    } catch (err) {
      els.mermaidView.innerHTML = `<p class="text-rose-300">Unable to render Mermaid SVG (${escapeHtml(err.message)}). Inspect raw Mermaid source instead.</p>`;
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

  function renderFindingsTable() {
    if (!state.report) return;
    const findings = state.report.score.findings || [];
    const selectedRule = els.filterRule.value;
    const selectedSeverity = els.filterSeverity.value;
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

    els.findingsCountLabel.textContent = `Showing ${filtered.length} of ${findings.length} findings`;

    if (filtered.length === 0) {
      els.findingsBody.innerHTML =
        '<tr><td colspan="7" class="px-4 py-6 text-center text-slate-400">No findings match the current filters.</td></tr>';
      return;
    }

    els.findingsBody.innerHTML = filtered
      .map(({ item, idx }) => {
        const shortFile = item.file_path.split("/").slice(-2).join("/");
        const hasSnippets = Boolean(item.before_snippet || item.after_snippet);
        const isExpanded = state.expandedFindings.has(idx);
        const impactVal = Number(item.estimated_impact || 0);
        const impactBadge =
          impactVal > 0
            ? `<span class="inline-flex rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2 py-0.5 font-mono text-[11px] text-emerald-300">+${impactVal.toFixed(1)}</span>`
            : '<span class="font-mono text-slate-500">0.0</span>';

        const toggleBtn = hasSnippets
          ? `<button type="button" data-toggle-fix="${idx}" class="toggle-fix-btn rounded border border-indigo-500/40 bg-indigo-500/10 px-2.5 py-1 font-medium text-indigo-200 hover:bg-indigo-500/25">${isExpanded ? "Hide Fix" : "View Fix"}</button>`
          : '<span class="text-slate-500">—</span>';

        const mainRow = `
          <tr id="finding-row-${idx}" class="hover:bg-slate-800/40">
            <td class="whitespace-nowrap px-4 py-3 align-top">${severityBadge(item.severity)}</td>
            <td class="whitespace-nowrap px-4 py-3 align-top font-mono text-indigo-300">${escapeHtml(item.rule_name)}</td>
            <td class="whitespace-nowrap px-4 py-3 align-top font-mono text-slate-300" title="${escapeHtml(item.file_path)}">${escapeHtml(shortFile)}:${item.line_number}</td>
            <td class="whitespace-nowrap px-4 py-3 align-top">${impactBadge}</td>
            <td class="px-4 py-3 align-top text-slate-200">${escapeHtml(item.message)}</td>
            <td class="px-4 py-3 align-top text-slate-400">${escapeHtml(item.recommendation)}</td>
            <td class="whitespace-nowrap px-4 py-3 align-top">${toggleBtn}</td>
          </tr>
        `;

        if (!hasSnippets || !isExpanded) {
          return mainRow;
        }

        const drawerRow = `
          <tr id="finding-drawer-${idx}" class="bg-slate-950/90">
            <td colspan="7" class="px-4 py-4">
              <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <div class="rounded-lg border border-rose-500/30 bg-slate-900 p-3">
                  <div class="mb-2 flex items-center justify-between">
                    <span class="font-mono text-[11px] font-semibold uppercase tracking-wider text-rose-300">Before</span>
                  </div>
                  <pre class="overflow-x-auto font-mono text-xs text-slate-200">${escapeHtml(item.before_snippet || "")}</pre>
                </div>
                <div class="rounded-lg border border-emerald-500/30 bg-slate-900 p-3">
                  <div class="mb-2 flex items-center justify-between">
                    <span class="font-mono text-[11px] font-semibold uppercase tracking-wider text-emerald-300">After (Recommended)</span>
                    <button
                      type="button"
                      data-copy-snippet="${idx}"
                      class="copy-after-btn rounded border border-slate-700 bg-slate-950 px-2 py-0.5 text-[11px] text-slate-300 hover:border-emerald-500/50 hover:text-white"
                    >
                      Copy After Snippet
                    </button>
                  </div>
                  <pre class="overflow-x-auto font-mono text-xs text-emerald-100">${escapeHtml(item.after_snippet || "")}</pre>
                </div>
              </div>
            </td>
          </tr>
        `;
        return mainRow + drawerRow;
      })
      .join("");

    els.findingsBody.querySelectorAll(".toggle-fix-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-toggle-fix"));
        if (state.expandedFindings.has(idx)) {
          state.expandedFindings.delete(idx);
        } else {
          state.expandedFindings.add(idx);
        }
        renderFindingsTable();
      });
    });

    els.findingsBody.querySelectorAll(".copy-after-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const idx = Number(btn.getAttribute("data-copy-snippet"));
        const target = findings[idx];
        if (!target || !target.after_snippet || !navigator.clipboard) return;
        await navigator.clipboard.writeText(target.after_snippet);
        const original = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => {
          btn.textContent = original;
        }, 1500);
      });
    });
  }

  async function renderReport(report) {
    state.report = report;
    state.expandedFindings.clear();
    const { project, score, graph, parse_errors: parseErrors } = report;

    els.emptyState.classList.add("hidden");
    els.resultsContainer.classList.remove("hidden");

    els.overallScore.textContent = score.overall_score.toFixed(1);
    els.overallGrade.textContent = score.grade;
    els.overallGrade.className = gradeRingClasses(score.grade);

    els.statFiles.textContent = project.total_files;
    els.statModules.textContent = project.parsed_modules;
    els.statClasses.textContent = project.total_classes;
    els.statFindings.textContent = score.findings.length;
    els.auditedRoot.textContent = `Audited root: ${project.root_path}`;

    renderParseErrors(parseErrors);
    renderPillarCards(score.rule_results);
    renderHealthSummary(score.strengths, score.weaknesses);
    renderTopWins(score.top_wins, score.potential_score_gain);
    renderChart(score.rule_results);
    populateRuleFilter(score.rule_results);
    renderFindingsTable();
    await renderMermaid(graph.mermaid);
  }

  async function executeAudit(endpoint, options = {}) {
    clearStatus();
    setLoading(true);
    try {
      const response = await fetch(endpoint, options);
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || `Request failed with HTTP ${response.status}`);
      }
      await renderReport(data);
    } catch (err) {
      showStatus(err.message || "Audit request failed.", "error");
    } finally {
      setLoading(false);
    }
  }

  els.form.addEventListener("submit", (event) => {
    event.preventDefault();
    const projectPath = els.pathInput.value.trim();
    if (!projectPath) return;
    executeAudit("/api/audit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ project_path: projectPath }),
    });
  });

  els.selfAuditBtn.addEventListener("click", () => {
    executeAudit("/api/self-audit");
  });

  els.toggleParseBtn.addEventListener("click", () => {
    const isHidden = els.parseDetails.classList.toggle("hidden");
    els.toggleParseBtn.setAttribute("aria-expanded", String(!isHidden));
    els.parseChevron.textContent = isHidden ? "[Show details]" : "[Hide details]";
  });

  els.radarBtn.addEventListener("click", () => {
    state.chartType = "radar";
    els.radarBtn.className = "rounded-md bg-indigo-600 px-2.5 py-1 font-medium text-white";
    els.barBtn.className = "rounded-md px-2.5 py-1 font-medium text-slate-400 hover:text-slate-200";
    if (state.report) renderChart(state.report.score.rule_results);
  });

  els.barBtn.addEventListener("click", () => {
    state.chartType = "bar";
    els.barBtn.className = "rounded-md bg-indigo-600 px-2.5 py-1 font-medium text-white";
    els.radarBtn.className = "rounded-md px-2.5 py-1 font-medium text-slate-400 hover:text-slate-200";
    if (state.report) renderChart(state.report.score.rule_results);
  });

  els.toggleMermaidBtn.addEventListener("click", () => {
    state.showRawMermaid = !state.showRawMermaid;
    els.mermaidRaw.classList.toggle("hidden", !state.showRawMermaid);
    els.mermaidView.classList.toggle("hidden", state.showRawMermaid);
    els.toggleMermaidBtn.textContent = state.showRawMermaid ? "View Rendered Diagram" : "View Raw Mermaid";
  });

  els.copyMermaidBtn.addEventListener("click", async () => {
    if (!state.report || !navigator.clipboard) return;
    await navigator.clipboard.writeText(state.report.graph.mermaid);
    const original = els.copyMermaidBtn.textContent;
    els.copyMermaidBtn.textContent = "Copied!";
    setTimeout(() => {
      els.copyMermaidBtn.textContent = original;
    }, 1500);
  });

  [els.filterRule, els.filterSeverity].forEach((control) => {
    control.addEventListener("change", renderFindingsTable);
  });
  els.filterSearch.addEventListener("input", renderFindingsTable);
})();
