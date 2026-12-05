(() => {
  "use strict";

  let dagreRegistered = false;

  const instance = {
    cy: null,
    containerEl: null,
    toolbarEl: null,
    inspectorEl: null,
    graph: null,
    findings: [],
    reducedMotion: false,
    isDark: true,
    onOpenFinding: null,
    onOpenFindingsForFile: null,
    selectedNodeId: null,
    focusNodeId: null,
    filters: {
      search: "",
      packageName: "all",
      groupByPackage: true,
      hideExternal: false,
      issuesOnly: false,
      abstractOnly: false,
      rankDir: "TB",
    },
    keyHandler: null,
  };

  function escapeHtml(text) {
    return String(text)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#39;");
  }

  function ensureDagreRegistered() {
    if (!dagreRegistered && window.cytoscape && window.cytoscapeDagre) {
      window.cytoscape.use(window.cytoscapeDagre);
      dagreRegistered = true;
    }
  }

  function formatNodeLabel(node, detailed) {
    if (node.is_external) {
      return `«external»\n${node.label}`;
    }
    const header = node.is_abstract ? `«abstract»\n${node.label}` : node.label;
    if (!detailed) return node.label;
    const findingsTag = node.findings_count > 0 ? ` · ${node.findings_count}!` : "";
    return `${header}\n${node.methods_count}m · ${node.attributes_count}a${findingsTag}`;
  }

  function kindChip(kind) {
    if (kind === "abstract") {
      return '<span class="chip border-indigo-500/35 bg-indigo-500/10 text-indigo-800 dark:border-indigo-500/40 dark:bg-indigo-500/15 dark:text-indigo-200">abstract</span>';
    }
    if (kind === "exception") return '<span class="chip-bad">exception</span>';
    if (kind === "external") return '<span class="chip-neutral">external</span>';
    return '<span class="chip border-slate-300 bg-slate-100 text-slate-700 dark:border-slate-600 dark:bg-slate-800 dark:text-slate-200">class</span>';
  }

  function severityChip(sev) {
    if (sev === "error") return '<span class="chip-bad">error</span>';
    if (sev === "warning") return '<span class="chip-warn">warning</span>';
    if (sev === "info") return '<span class="chip-info">info</span>';
    return '<span class="chip-good">clean</span>';
  }

  function getFindingsForNode(node) {
    if (!node || node.is_external || !node.file_path) return [];
    return instance.findings.filter((f) => {
      if (f.file_path !== node.file_path) return false;
      const inEnd = node.end_line == null || f.line_number <= node.end_line;
      return f.line_number >= node.line_number && inEnd;
    });
  }

  function buildCytoscapeElements() {
    const rawNodes = instance.graph.nodes || [];
    const rawEdges = instance.graph.edges || [];
    const { packageName, groupByPackage, hideExternal, issuesOnly, abstractOnly } = instance.filters;

    const visibleNodes = rawNodes.filter((n) => {
      if (hideExternal && n.is_external) return false;
      if (packageName !== "all" && !n.is_external && n.package !== packageName) return false;
      if (issuesOnly && !n.is_external && n.findings_count === 0) return false;
      if (abstractOnly && !n.is_abstract) return false;
      return true;
    });

    const visibleIds = new Set(visibleNodes.map((n) => n.id));
    // Keep external bases only if connected to at least one visible project node when filters are active
    if (packageName !== "all" || issuesOnly || abstractOnly) {
      const connectedExternals = new Set();
      rawEdges.forEach((e) => {
        if (visibleIds.has(e.target)) connectedExternals.add(e.source);
      });
      visibleNodes.forEach((n) => {
        if (n.is_external && !connectedExternals.has(n.id)) {
          visibleIds.delete(n.id);
        }
      });
    }

    const finalNodes = visibleNodes.filter((n) => visibleIds.has(n.id));
    const elements = [];

    if (groupByPackage) {
      const activePackages = new Set();
      finalNodes.forEach((n) => {
        if (!n.is_external && n.package) activePackages.add(n.package);
      });
      [...activePackages].sort().forEach((pkg) => {
        elements.push({
          data: {
            id: `pkg:${pkg}`,
            label: `${pkg}/`,
            isPackage: true,
          },
        });
      });
    }

    finalNodes.forEach((n) => {
      const displayLabel = formatNodeLabel(n, true);
      const compactLabel = formatNodeLabel(n, false);
      const labelLines = displayLabel.split("\n");
      const maxChars = Math.max(...labelLines.map((line) => line.length), 8);
      const nodeWidth = Math.max(n.is_external ? 96 : 124, maxChars * 7.2 + 28);
      const nodeHeight = Math.max(n.is_external ? 36 : 46, labelLines.length * 16 + 20);
      const data = {
        ...n,
        isPackage: false,
        displayLabel,
        compactLabel,
        nodeWidth: Math.round(nodeWidth),
        nodeHeight: Math.round(nodeHeight),
      };
      if (groupByPackage && !n.is_external && n.package) {
        data.parent = `pkg:${n.package}`;
      }
      elements.push({ data });
    });

    rawEdges.forEach((e, idx) => {
      if (visibleIds.has(e.source) && visibleIds.has(e.target)) {
        elements.push({
          data: {
            id: `edge-${idx}`,
            source: e.source,
            target: e.target,
          },
        });
      }
    });

    return elements;
  }

  function buildCytoscapeStyles(isDark = true) {
    return [
      {
        selector: "node[?isPackage]",
        style: {
          "background-color": isDark ? "#0f172a" : "#e2e8f0",
          "background-opacity": isDark ? 0.45 : 0.4,
          "border-color": isDark ? "#334155" : "#cbd5e1",
          "border-width": 1,
          "border-style": "dashed",
          shape: "roundrectangle",
          label: "data(label)",
          "text-valign": "top",
          "text-halign": "center",
          "text-margin-y": -6,
          "font-size": 11,
          "font-family": "ui-monospace, monospace",
          color: isDark ? "#94a3b8" : "#475569",
          padding: "20px",
        },
      },
      {
        selector: "node[!isPackage]",
        style: {
          "background-color": isDark ? "#0f172a" : "#ffffff",
          "border-color": isDark ? "#475569" : "#94a3b8",
          "border-width": 1.5,
          shape: "roundrectangle",
          width: "data(nodeWidth)",
          height: "data(nodeHeight)",
          padding: "10px",
          label: "data(displayLabel)",
          "text-wrap": "wrap",
          "text-valign": "center",
          "text-halign": "center",
          "font-size": 11,
          "font-family": "ui-sans-serif, system-ui, sans-serif",
          color: isDark ? "#e2e8f0" : "#0f172a",
        },
      },
      {
        selector: 'node[kind = "abstract"]',
        style: {
          "background-color": isDark ? "#1e1b4b" : "#eef2ff",
          "border-color": isDark ? "#818cf8" : "#6366f1",
          "border-style": "dashed",
          "border-width": 2,
          color: isDark ? "#e0e7ff" : "#312e81",
        },
      },
      {
        selector: 'node[kind = "exception"]',
        style: {
          "background-color": isDark ? "#26121d" : "#fff1f2",
          "border-color": isDark ? "#fb7185" : "#e11d48",
          color: isDark ? "#fecdd3" : "#881337",
        },
      },
      {
        selector: 'node[kind = "external"]',
        style: {
          "background-color": isDark ? "#020617" : "#f1f5f9",
          "border-color": isDark ? "#475569" : "#94a3b8",
          "border-style": "dotted",
          "border-width": 1,
          shape: "round-tag",
          padding: "8px",
          "font-size": 10,
          color: isDark ? "#94a3b8" : "#475569",
        },
      },
      {
        selector: 'node[worst_severity = "error"]',
        style: {
          "border-color": isDark ? "#fb7185" : "#e11d48",
          "border-width": 2.5,
        },
      },
      {
        selector: 'node[worst_severity = "warning"]',
        style: {
          "border-color": isDark ? "#fbbf24" : "#d97706",
          "border-width": 2.5,
        },
      },
      {
        selector: 'node[worst_severity = "info"]',
        style: {
          "border-color": isDark ? "#38bdf8" : "#0284c7",
          "border-width": 2,
        },
      },
      {
        selector: "edge",
        style: {
          width: 1.5,
          "line-color": isDark ? "#64748b" : "#94a3b8",
          "curve-style": "bezier",
          "source-arrow-shape": "triangle",
          "source-arrow-fill": "hollow",
          "source-arrow-color": isDark ? "#64748b" : "#94a3b8",
          "arrow-scale": 1.1,
        },
      },
      {
        selector: ".highlighted",
        style: {
          "border-color": isDark ? "#a5b4fc" : "#4f46e5",
          "line-color": isDark ? "#818cf8" : "#4f46e5",
          "source-arrow-color": isDark ? "#818cf8" : "#4f46e5",
          "border-width": 2.5,
          "z-index": 20,
        },
      },
      {
        selector: "node:selected",
        style: {
          "border-color": isDark ? "#38bdf8" : "#0284c7",
          "border-width": 3,
          "overlay-color": isDark ? "#38bdf8" : "#0284c7",
          "overlay-opacity": 0.14,
        },
      },
      {
        selector: ".faded",
        style: {
          opacity: 0.16,
        },
      },
      {
        selector: ".focus-hidden",
        style: {
          display: "none",
        },
      },
    ];
  }

  function runLayout() {
    if (!instance.cy) return;
    const layoutOpts = window.cytoscapeDagre
      ? {
          name: "dagre",
          rankDir: instance.filters.rankDir,
          nodeSep: 42,
          rankSep: 84,
          edgeSep: 20,
          padding: 32,
          animate: !instance.reducedMotion,
          animationDuration: 250,
        }
      : {
          name: "breadthfirst",
          directed: true,
          padding: 32,
        };
    instance.cy.layout(layoutOpts).run();
    updateZoomLabels();
  }

  function updateZoomLabels() {
    if (!instance.cy) return;
    const detailed = instance.cy.zoom() >= 0.65;
    instance.cy.nodes("[!isPackage]").forEach((node) => {
      node.style("label", detailed ? node.data("displayLabel") : node.data("compactLabel"));
    });
  }

  function clearFocusMode() {
    instance.focusNodeId = null;
    const banner = document.getElementById("graph-focus-banner");
    if (banner) banner.classList.add("hidden");
    if (instance.cy) {
      instance.cy.elements().removeClass("focus-hidden");
      instance.cy.fit(undefined, 32);
    }
  }

  function applyFocusMode(node) {
    if (!instance.cy || !node || node.data("isPackage")) return;
    if (instance.focusNodeId === node.id()) {
      clearFocusMode();
      return;
    }
    instance.focusNodeId = node.id();
    const lineage = node.closedNeighborhood().union(node.predecessors()).union(node.successors());
    const parents = lineage.parents();
    const keep = lineage.union(parents);
    instance.cy.elements().addClass("focus-hidden");
    keep.removeClass("focus-hidden");
    instance.cy.fit(keep, 40);

    const banner = document.getElementById("graph-focus-banner");
    const label = document.getElementById("graph-focus-label");
    if (banner && label) {
      label.textContent = `Lineage focus: ${node.data("label")}`;
      banner.classList.remove("hidden");
    }
  }

  function selectAndCenterNode(nodeId) {
    if (!instance.cy) return;
    const target = instance.cy.getElementById(nodeId);
    if (!target || target.empty()) return;
    instance.cy.nodes().unselect();
    target.select();
    instance.cy.animate(
      {
        center: { eles: target },
        zoom: Math.max(instance.cy.zoom(), 1.0),
      },
      { duration: instance.reducedMotion ? 0 : 250 }
    );
    renderInspector(target.data());
  }

  function renderDefaultInspector() {
    if (!instance.inspectorEl) return;
    const nodes = (instance.graph && instance.graph.nodes) || [];
    const projectNodes = nodes.filter((n) => !n.is_external);
    const packages = (instance.graph && instance.graph.packages) || [];
    const abstractCount = projectNodes.filter((n) => n.is_abstract).length;
    const maxDepth = projectNodes.reduce((m, n) => Math.max(m, n.depth || 0), 0);
    const withFindings = projectNodes.filter((n) => n.findings_count > 0).length;

    instance.inspectorEl.innerHTML = `
      <div class="space-y-4">
        <div>
          <h3 class="text-sm font-semibold text-slate-900 dark:text-slate-100">Class Inspector</h3>
          <p class="mt-1 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
            Click any class node to inspect its attributes, methods, inheritance lineage, and findings. Double-click a node to isolate its lineage.
          </p>
        </div>
        <div class="grid grid-cols-2 gap-2.5 text-xs">
          <div class="rounded-lg border border-slate-200 bg-white p-2.5 dark:border-slate-800 dark:bg-slate-900/70">
            <span class="text-slate-600 dark:text-slate-400">Project Classes</span>
            <p class="mt-0.5 font-mono text-base font-semibold text-slate-900 dark:text-slate-100">${projectNodes.length}</p>
          </div>
          <div class="rounded-lg border border-slate-200 bg-white p-2.5 dark:border-slate-800 dark:bg-slate-900/70">
            <span class="text-slate-600 dark:text-slate-400">Packages</span>
            <p class="mt-0.5 font-mono text-base font-semibold text-slate-900 dark:text-slate-100">${packages.length}</p>
          </div>
          <div class="rounded-lg border border-slate-200 bg-white p-2.5 dark:border-slate-800 dark:bg-slate-900/70">
            <span class="text-slate-600 dark:text-slate-400">Abstract / ABC</span>
            <p class="mt-0.5 font-mono text-base font-semibold text-indigo-700 dark:text-indigo-300">${abstractCount}</p>
          </div>
          <div class="rounded-lg border border-slate-200 bg-white p-2.5 dark:border-slate-800 dark:bg-slate-900/70">
            <span class="text-slate-600 dark:text-slate-400">Max Depth</span>
            <p class="mt-0.5 font-mono text-base font-semibold ${maxDepth > 3 ? "tone-warn" : "tone-good"}">${maxDepth}</p>
          </div>
        </div>
        ${
          withFindings > 0
            ? `<p class="rounded-lg border border-amber-500/30 bg-amber-50 px-3 py-2 text-xs text-amber-900 dark:bg-amber-950/20 dark:text-amber-200">${withFindings} class(es) have active OOP findings. Enable <strong>Issues only</strong> in the toolbar to isolate them.</p>`
            : `<p class="rounded-lg border border-emerald-500/30 bg-emerald-50 px-3 py-2 text-xs text-emerald-900 dark:bg-emerald-950/20 dark:text-emerald-200">All ${projectNodes.length} classes pass OOP rules cleanly.</p>`
        }
      </div>
    `;
  }

  function renderInspector(nodeData) {
    if (!instance.inspectorEl) return;
    if (!nodeData || nodeData.isPackage) {
      instance.selectedNodeId = null;
      renderDefaultInspector();
      return;
    }

    instance.selectedNodeId = nodeData.id;
    const edges = (instance.graph && instance.graph.edges) || [];
    const nodesById = new Map((instance.graph.nodes || []).map((n) => [n.id, n]));

    const baseIds = edges.filter((e) => e.target === nodeData.id).map((e) => e.source);
    const subIds = edges.filter((e) => e.source === nodeData.id).map((e) => e.target);
    const classFindings = getFindingsForNode(nodeData);

    const visSymbol = { public: "+", protected: "#", private: "-" };
    const attrs = nodeData.attributes || [];
    const methods = nodeData.methods || [];
    const shortFile = nodeData.file_path ? nodeData.file_path.split("/").slice(-2).join("/") : "";

    const renderRelPills = (ids, emptyLabel) => {
      if (ids.length === 0) return `<span class="text-xs text-slate-500 dark:text-slate-400">${emptyLabel}</span>`;
      return ids
        .map((id) => {
          const target = nodesById.get(id);
          const label = target ? target.label : id;
          return `<button type="button" data-nav-node="${escapeHtml(id)}" class="nav-node-btn chip-neutral hover:border-indigo-500 hover:text-indigo-700 dark:hover:border-indigo-400 dark:hover:text-white">${escapeHtml(label)}</button>`;
        })
        .join(" ");
    };

    const attrsHtml = attrs.length
      ? `<ul class="space-y-1 font-mono text-[11px]">${attrs
          .map(
            (a) => `
          <li class="flex items-center justify-between gap-2 rounded border border-slate-200 bg-white px-2 py-1 text-slate-800 dark:border-transparent dark:bg-slate-900/70 dark:text-slate-200">
            <span><span class="text-indigo-600 dark:text-indigo-300">${visSymbol[a.visibility] || "+"}</span> ${escapeHtml(a.name)}</span>
            ${a.is_property_backed ? '<span class="rounded bg-emerald-500/15 px-1.5 py-0.5 text-[10px] text-emerald-800 dark:text-emerald-300">@property</span>' : ""}
          </li>`
          )
          .join("")}</ul>`
      : '<p class="text-xs text-slate-500 dark:text-slate-400">No attributes extracted.</p>';

    const methodsHtml = methods.length
      ? `<ul class="space-y-1 font-mono text-[11px]">${methods
          .map((m) => {
            const badges = [
              m.is_abstract ? '<span class="rounded bg-indigo-500/15 px-1 text-[10px] text-indigo-800 dark:bg-indigo-500/20 dark:text-indigo-300">abs</span>' : "",
              m.is_property ? '<span class="rounded bg-emerald-500/15 px-1 text-[10px] text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-300">prop</span>' : "",
              m.is_static ? '<span class="rounded bg-slate-200 px-1 text-[10px] text-slate-700 dark:bg-slate-700 dark:text-slate-300">static</span>' : "",
              m.is_classmethod ? '<span class="rounded bg-slate-200 px-1 text-[10px] text-slate-700 dark:bg-slate-700 dark:text-slate-300">cls</span>' : "",
            ]
              .filter(Boolean)
              .join(" ");
            return `
              <li class="flex items-center justify-between gap-2 rounded border border-slate-200 bg-white px-2 py-1 text-slate-800 dark:border-transparent dark:bg-slate-900/70 dark:text-slate-200">
                <span class="truncate"><span class="text-indigo-600 dark:text-indigo-300">${escapeHtml(m.visibility)}</span> ${escapeHtml(m.name)}(${escapeHtml((m.params || []).join(", "))})</span>
                <span class="flex shrink-0 items-center gap-1">${badges}</span>
              </li>`;
          })
          .join("")}</ul>`
      : '<p class="text-xs text-slate-500 dark:text-slate-400">No methods extracted.</p>';

    const findingsHtml = classFindings.length
      ? `<ul class="space-y-2">${classFindings
          .map(
            (f, i) => `
          <li class="rounded-lg border border-slate-200 bg-white p-2.5 text-xs dark:border-slate-800 dark:bg-slate-900/80">
            <div class="flex items-center justify-between gap-2">
              ${severityChip(f.severity)}
              <button type="button" data-inspector-finding="${i}" class="inspector-finding-btn rounded text-[11px] font-medium text-indigo-700 hover:text-indigo-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 dark:text-indigo-300 dark:hover:text-indigo-200">Show in Findings &rarr;</button>
            </div>
            <p class="mt-1.5 text-slate-800 dark:text-slate-200">${escapeHtml(f.message)}</p>
          </li>`
          )
          .join("")}</ul>`
      : '<p class="text-xs text-emerald-700 dark:text-emerald-300">No findings on this class.</p>';

    instance.inspectorEl.innerHTML = `
      <div class="max-h-[66vh] space-y-4 overflow-y-auto pr-1">
        <div class="flex items-start justify-between gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
          <div class="min-w-0">
            <div class="flex flex-wrap items-center gap-1.5">
              ${kindChip(nodeData.kind)}
              ${!nodeData.is_external ? severityChip(nodeData.worst_severity) : ""}
            </div>
            <h3 class="mt-2 truncate font-mono text-base font-bold text-slate-900 dark:text-white" title="${escapeHtml(nodeData.id)}">${escapeHtml(nodeData.label)}</h3>
            <p class="truncate font-mono text-[11px] text-slate-600 dark:text-slate-400">${escapeHtml(nodeData.module || "external")}</p>
            ${
              shortFile
                ? `<div class="mt-1.5 flex items-center gap-2">
                    <span class="font-mono text-[11px] text-slate-700 dark:text-slate-300">${escapeHtml(shortFile)}:${nodeData.line_number}</span>
                    <button id="inspector-copy-loc-btn" type="button" class="btn-ghost btn-sm py-0 text-[10px]">Copy</button>
                  </div>`
                : ""
            }
          </div>
          <button id="inspector-close-btn" type="button" class="btn-ghost btn-sm" aria-label="Close inspector">&times;</button>
        </div>

        <div class="space-y-2">
          <div class="flex items-center justify-between text-[11px] uppercase tracking-wider text-slate-600 dark:text-slate-400">
            <span>Inherits From</span>
            <span>Depth ${nodeData.depth || 0}</span>
          </div>
          <div class="flex flex-wrap gap-1.5">${renderRelPills(baseIds, "Root class (object)")}</div>
        </div>

        <div class="space-y-2">
          <div class="text-[11px] uppercase tracking-wider text-slate-600 dark:text-slate-400">Subclasses (${subIds.length})</div>
          <div class="flex flex-wrap gap-1.5">${renderRelPills(subIds, "No direct subclasses")}</div>
        </div>

        ${
          !nodeData.is_external
            ? `
          <div class="space-y-2">
            <div class="text-[11px] uppercase tracking-wider text-slate-600 dark:text-slate-400">Attributes (${attrs.length})</div>
            ${attrsHtml}
          </div>

          <div class="space-y-2">
            <div class="text-[11px] uppercase tracking-wider text-slate-600 dark:text-slate-400">Methods (${methods.length})</div>
            ${methodsHtml}
          </div>

          <div class="space-y-2">
            <div class="flex items-center justify-between">
              <span class="text-[11px] uppercase tracking-wider text-slate-600 dark:text-slate-400">Class Findings (${classFindings.length})</span>
              ${
                classFindings.length > 0
                  ? '<button id="inspector-file-findings-btn" type="button" class="rounded text-[11px] text-indigo-700 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-400 dark:text-indigo-300">Filter file</button>'
                  : ""
              }
            </div>
            ${findingsHtml}
          </div>
        `
            : ""
        }
      </div>
    `;

    const closeBtn = document.getElementById("inspector-close-btn");
    if (closeBtn) {
      closeBtn.addEventListener("click", () => {
        if (instance.cy) instance.cy.nodes().unselect();
        renderDefaultInspector();
      });
    }

    const copyLocBtn = document.getElementById("inspector-copy-loc-btn");
    if (copyLocBtn && navigator.clipboard) {
      copyLocBtn.addEventListener("click", () => {
        navigator.clipboard.writeText(`${nodeData.file_path}:${nodeData.line_number}`);
        copyLocBtn.textContent = "Copied!";
        setTimeout(() => {
          copyLocBtn.textContent = "Copy";
        }, 1400);
      });
    }

    const filterFileBtn = document.getElementById("inspector-file-findings-btn");
    if (filterFileBtn && instance.onOpenFindingsForFile) {
      filterFileBtn.addEventListener("click", () => {
        instance.onOpenFindingsForFile(nodeData.file_path);
      });
    }

    instance.inspectorEl.querySelectorAll(".nav-node-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const targetId = btn.getAttribute("data-nav-node");
        if (targetId) selectAndCenterNode(targetId);
      });
    });

    instance.inspectorEl.querySelectorAll(".inspector-finding-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.getAttribute("data-inspector-finding"));
        const targetFinding = classFindings[idx];
        if (targetFinding && instance.onOpenFinding) {
          instance.onOpenFinding(targetFinding);
        }
      });
    });
  }

  function renderToolbar() {
    if (!instance.toolbarEl || !instance.graph) return;
    const nodes = instance.graph.nodes || [];
    const packages = instance.graph.packages || [];
    const datalistOptions = nodes
      .map((n) => `<option value="${escapeHtml(n.label)}" data-id="${escapeHtml(n.id)}"></option>`)
      .join("");
    const pkgOptions = ['<option value="all">All Packages</option>']
      .concat(packages.map((p) => `<option value="${escapeHtml(p.id)}">${escapeHtml(p.label)} (${p.class_count})</option>`))
      .join("");

    instance.toolbarEl.innerHTML = `
      <div class="flex flex-1 flex-wrap items-center gap-2">
        <input
          id="graph-search-input"
          type="search"
          list="graph-class-datalist"
          placeholder="Find class (Enter)..."
          aria-label="Search class in hierarchy"
          class="input-control w-44 px-2.5 py-1.5 text-xs"
        />
        <datalist id="graph-class-datalist">${datalistOptions}</datalist>

        <select
          id="graph-pkg-filter"
          aria-label="Filter graph by package"
          class="input-control px-2.5 py-1.5 text-xs"
        >
          ${pkgOptions}
        </select>

        <button id="graph-toggle-pkg" type="button" aria-pressed="${String(instance.filters.groupByPackage)}" class="seg-item border border-slate-300 dark:border-slate-800">Group packages</button>
        <button id="graph-toggle-ext" type="button" aria-pressed="${String(instance.filters.hideExternal)}" class="seg-item border border-slate-300 dark:border-slate-800">Hide external</button>
        <button id="graph-toggle-issues" type="button" aria-pressed="${String(instance.filters.issuesOnly)}" class="seg-item border border-slate-300 dark:border-slate-800">Issues only</button>
        <button id="graph-toggle-abs" type="button" aria-pressed="${String(instance.filters.abstractOnly)}" class="seg-item border border-slate-300 dark:border-slate-800">Abstract only</button>
      </div>

      <div class="flex flex-wrap items-center gap-1.5">
        <div class="seg" role="group" aria-label="Layout direction">
          <button id="graph-dir-tb" type="button" aria-pressed="${String(instance.filters.rankDir === "TB")}" class="seg-item">Top-Down</button>
          <button id="graph-dir-lr" type="button" aria-pressed="${String(instance.filters.rankDir === "LR")}" class="seg-item">Left-Right</button>
        </div>
        <button id="graph-zoom-out" type="button" class="btn-ghost btn-sm" aria-label="Zoom out graph">-</button>
        <button id="graph-fit" type="button" class="btn-ghost btn-sm" title="Fit diagram (F)">Fit</button>
        <button id="graph-zoom-in" type="button" class="btn-ghost btn-sm" aria-label="Zoom in graph">+</button>
        <button id="graph-reset" type="button" class="btn-ghost btn-sm">Reset</button>
      </div>
    `;

    const searchInput = document.getElementById("graph-search-input");
    const pkgFilter = document.getElementById("graph-pkg-filter");
    const togglePkg = document.getElementById("graph-toggle-pkg");
    const toggleExt = document.getElementById("graph-toggle-ext");
    const toggleIssues = document.getElementById("graph-toggle-issues");
    const toggleAbs = document.getElementById("graph-toggle-abs");
    const dirTb = document.getElementById("graph-dir-tb");
    const dirLr = document.getElementById("graph-dir-lr");

    if (pkgFilter) pkgFilter.value = instance.filters.packageName;

    function rebuildGraph() {
      if (!instance.cy) return;
      clearFocusMode();
      instance.cy.json({ elements: buildCytoscapeElements() });
      runLayout();
      renderDefaultInspector();
    }

    if (searchInput) {
      searchInput.addEventListener("keydown", (event) => {
        if (event.key !== "Enter") return;
        event.preventDefault();
        const q = searchInput.value.trim().toLowerCase();
        if (!q) return;
        const match =
          nodes.find((n) => n.label.toLowerCase() === q) ||
          nodes.find((n) => n.label.toLowerCase().includes(q));
        if (match) selectAndCenterNode(match.id);
      });
    }

    if (pkgFilter) {
      pkgFilter.addEventListener("change", () => {
        instance.filters.packageName = pkgFilter.value;
        rebuildGraph();
      });
    }

    function bindToggle(btn, key) {
      if (!btn) return;
      btn.addEventListener("click", () => {
        instance.filters[key] = !instance.filters[key];
        btn.setAttribute("aria-pressed", String(instance.filters[key]));
        rebuildGraph();
      });
    }

    bindToggle(togglePkg, "groupByPackage");
    bindToggle(toggleExt, "hideExternal");
    bindToggle(toggleIssues, "issuesOnly");
    bindToggle(toggleAbs, "abstractOnly");

    if (dirTb && dirLr) {
      dirTb.addEventListener("click", () => {
        instance.filters.rankDir = "TB";
        dirTb.setAttribute("aria-pressed", "true");
        dirLr.setAttribute("aria-pressed", "false");
        runLayout();
      });
      dirLr.addEventListener("click", () => {
        instance.filters.rankDir = "LR";
        dirLr.setAttribute("aria-pressed", "true");
        dirTb.setAttribute("aria-pressed", "false");
        runLayout();
      });
    }

    const zoomIn = document.getElementById("graph-zoom-in");
    const zoomOut = document.getElementById("graph-zoom-out");
    const fitBtn = document.getElementById("graph-fit");
    const resetBtn = document.getElementById("graph-reset");
    const exitFocusBtn = document.getElementById("graph-exit-focus-btn");

    if (zoomIn) zoomIn.addEventListener("click", () => instance.cy && instance.cy.zoom(instance.cy.zoom() * 1.25));
    if (zoomOut) zoomOut.addEventListener("click", () => instance.cy && instance.cy.zoom(instance.cy.zoom() * 0.8));
    if (fitBtn) fitBtn.addEventListener("click", () => instance.cy && instance.cy.fit(undefined, 32));
    if (exitFocusBtn) exitFocusBtn.addEventListener("click", clearFocusMode);
    if (resetBtn) {
      resetBtn.addEventListener("click", () => {
        instance.filters = {
          search: "",
          packageName: "all",
          groupByPackage: true,
          hideExternal: false,
          issuesOnly: false,
          abstractOnly: false,
          rankDir: "TB",
        };
        renderToolbar();
        rebuildGraph();
      });
    }
  }

  function mount(containerEl, graph, options = {}) {
    destroy();
    if (!containerEl || !graph) return;

    instance.containerEl = containerEl;
    instance.toolbarEl = options.toolbarEl || null;
    instance.inspectorEl = options.inspectorEl || null;
    instance.graph = graph;
    instance.findings = options.findings || [];
    instance.reducedMotion = Boolean(options.reducedMotion);
    instance.isDark = options.isDark !== undefined ? Boolean(options.isDark) : true;
    instance.onOpenFinding = options.onOpenFinding || null;
    instance.onOpenFindingsForFile = options.onOpenFindingsForFile || null;

    if ((graph.nodes || []).length > 150) {
      instance.filters.hideExternal = true;
    }

    renderToolbar();
    renderDefaultInspector();

    if (typeof window.cytoscape === "undefined") {
      containerEl.innerHTML =
        '<div class="flex h-full items-center justify-center p-6 text-xs text-slate-600 dark:text-slate-300">Graph engine unavailable. Switch to UML or Source view.</div>';
      return;
    }

    ensureDagreRegistered();

    instance.cy = window.cytoscape({
      container: containerEl,
      elements: buildCytoscapeElements(),
      style: buildCytoscapeStyles(instance.isDark),
      minZoom: 0.25,
      maxZoom: 2.5,
    });

    instance.cy.on("zoom", updateZoomLabels);

    instance.cy.on("mouseover", "node[!isPackage]", (event) => {
      const node = event.target;
      const connected = node.union(node.predecessors()).union(node.successors());
      instance.cy.elements().not(connected).not("node[?isPackage]").addClass("faded");
      connected.addClass("highlighted");
    });

    instance.cy.on("mouseout", "node[!isPackage]", () => {
      instance.cy.elements().removeClass("faded highlighted");
    });

    instance.cy.on("tap", "node[!isPackage]", (event) => {
      renderInspector(event.target.data());
    });

    instance.cy.on("dbltap", "node[!isPackage]", (event) => {
      applyFocusMode(event.target);
    });

    instance.cy.on("tap", (event) => {
      if (event.target === instance.cy) {
        renderDefaultInspector();
      }
    });

    instance.keyHandler = (event) => {
      if (!instance.cy) return;
      const panel = document.getElementById("panel-architecture");
      if (!panel || panel.classList.contains("hidden")) return;
      const tag = (event.target && event.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (event.key === "f" || event.key === "F") {
        event.preventDefault();
        instance.cy.fit(undefined, 32);
      } else if (event.key === "Escape") {
        clearFocusMode();
      }
    };
    document.addEventListener("keydown", instance.keyHandler);

    runLayout();
  }

  function resize() {
    if (!instance.cy) return;
    instance.cy.resize();
    instance.cy.fit(undefined, 32);
  }

  function fit() {
    if (instance.cy) instance.cy.fit(undefined, 32);
  }

  function setTheme(isDark) {
    instance.isDark = Boolean(isDark);
    if (instance.cy) {
      instance.cy.style(buildCytoscapeStyles(instance.isDark)).update();
    }
  }

  function exportPng() {
    if (!instance.cy) return;
    const dataUrl = instance.cy.png({
      full: true,
      scale: 2,
      bg: instance.isDark ? "#020617" : "#f8fafc",
    });
    const link = document.createElement("a");
    link.href = dataUrl;
    link.download = "pyoop-class-hierarchy.png";
    document.body.appendChild(link);
    link.click();
    link.remove();
  }

  function destroy() {
    if (instance.keyHandler) {
      document.removeEventListener("keydown", instance.keyHandler);
      instance.keyHandler = null;
    }
    if (instance.cy) {
      instance.cy.destroy();
      instance.cy = null;
    }
    instance.focusNodeId = null;
    instance.selectedNodeId = null;
  }

  window.ClassGraph = { mount, resize, fit, setTheme, exportPng, destroy };
})();
