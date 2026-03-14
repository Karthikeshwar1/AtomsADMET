(function () {
    "use strict";

    const $ = (sel) => document.querySelector(sel);
    const $$ = (sel) => document.querySelectorAll(sel);

    const els = {
        input: $("#smiles-input"),
        resolvedSmiles: $("#resolved-smiles"),
        analyzeBtn: $("#analyze-btn"),
        results: $("#results"),
        scoreGrid: $("#score-grid"),
        scoreVerdict: $("#score-verdict"),
        tweakList: $("#tweak-list"),
        errorContainer: $("#error-container"),
        scoreSection: $("#score-section"),
        tweakSection: $("#tweak-section"),
        viewerSection: $("#viewer-section"),
        viewerSelect: $("#viewer-select"),
        viewerContainer: $("#viewer-container"),
        viewerPlaceholder: $("#viewer-placeholder"),
        viewer3d: $("#viewer-3d"),
        viewerLoading: $("#viewer-loading"),
    };

    const CATEGORIES = {
        Absorption: "How well the molecule gets into the body (e.g. gut, solubility).",
        Distribution: "Where the molecule goes (e.g. brain penetration, efflux pumps).",
        Metabolism: "How enzymes break it down or interact (affects half-life and drug–drug interactions).",
        Toxicity: "Safety-related endpoints (cardiac, liver, DNA damage risk).",
    };

    let state = {
        scoreData: null,
        tweakData: null,
        viewerInstance: null,
        radarCharts: [],
        viewerOptions: [],
    };

    /* ── API ── */

    async function api(endpoint, smiles) {
        const res = await fetch(endpoint, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ smiles }),
        });
        if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: res.statusText }));
            throw new Error(err.detail || "Request failed");
        }
        return res.json();
    }

    async function fetchSdf(smiles) {
        const res = await fetch(`/structure3d?smiles=${encodeURIComponent(smiles)}`);
        if (!res.ok) throw new Error("Failed to load 3D structure");
        return res.text();
    }

    /* ── 3D Viewer ── */

    function buildViewerOptions() {
        const opts = [{ value: "input", label: "Input molecule", smiles: state.scoreData?.smiles || "", highlight: [] }];
        if (state.tweakData?.tweaks) {
            state.tweakData.tweaks.forEach((t, i) => {
                const r = t.rank || i + 1;
                opts.push({ value: `tweak-${i}-before`, label: `Suggestion ${r}: Before`, smiles: t.smiles_before, highlight: [] });
                opts.push({ value: `tweak-${i}-after`, label: `Suggestion ${r}: After`, smiles: t.smiles_after, highlight: t.highlight_atom_indices || [] });
            });
        }
        state.viewerOptions = opts;
        return opts;
    }

    function populateViewerSelect() {
        const options = buildViewerOptions();
        els.viewerSelect.innerHTML = options.map((o) => `<option value="${esc(o.value)}">${esc(o.label)}</option>`).join("");
        if (options.length > 0) {
            els.viewerSelect.value = options[0].value;
            loadViewerStructure(options[0]);
        }
    }

    function getViewerOption(value) {
        return state.viewerOptions.find((o) => o.value === value) || null;
    }

    function loadViewerStructure(opt) {
        if (!opt || !opt.smiles) return;

        els.viewerPlaceholder.classList.add("hidden");
        els.viewer3d.classList.remove("hidden");
        els.viewerLoading.classList.remove("hidden");
        els.viewer3d.classList.add("viewer-3d--fade");

        fetchSdf(opt.smiles)
            .then((sdf) => {
                if (!els.viewer3d) return;
                const el = els.viewer3d;
                if (typeof $3Dmol === "undefined") {
                    els.viewerLoading.classList.add("hidden");
                    return;
                }
                const viewerElId = el.id || "viewer-3d";
                if (state.viewerInstance) {
                    state.viewerInstance.clear();
                } else {
                    state.viewerInstance = $3Dmol.createViewer(viewerElId, {
                        backgroundColor: "0x0d0d0f",
                    });
                }
                state.viewerInstance.addModel(sdf, "sdf");
                state.viewerInstance.setStyle({}, { stick: { radius: 0.15 }, sphere: { scale: 0.3 } });
                if (opt.highlight && opt.highlight.length > 0) {
                    state.viewerInstance.setStyle(
                        { indices: opt.highlight },
                        { stick: { colors: ["orange"] }, sphere: { scale: 0.4, color: "orange" } }
                    );
                }
                state.viewerInstance.zoomTo();
                state.viewerInstance.render();
                els.viewerLoading.classList.add("hidden");
                els.viewer3d.classList.remove("viewer-3d--fade");
            })
            .catch(() => {
                els.viewerLoading.classList.add("hidden");
                els.viewer3d.classList.add("viewer-3d--fade");
            });
    }

    function onViewerSelectChange() {
        const val = els.viewerSelect.value;
        const opt = getViewerOption(val);
        if (opt) loadViewerStructure(opt);
    }

    /* ── Radar: normalize value to 0–1 for display (bigger = better) ── */

    const RADAR_NORM = {
        HIA_Hou: { dir: "above", min: 0, max: 1 },
        Caco2_Wang: { dir: "above", min: -8, max: -4 },
        Solubility_AqSolDB: { dir: "above", min: -8, max: 2 },
        BBB_Martins: { dir: "above", min: 0, max: 1 },
        CYP3A4_Veith: { dir: "below", min: 0, max: 1 },
        CYP2D6_Veith: { dir: "below", min: 0, max: 1 },
        hERG: { dir: "below", min: 0, max: 1 },
        AMES: { dir: "below", min: 0, max: 1 },
    };

    function normRadarValue(key, value) {
        const r = RADAR_NORM[key];
        if (!r) return Math.max(0, Math.min(1, value));
        let v = (value - r.min) / (r.max - r.min || 1);
        v = Math.max(0, Math.min(1, v));
        if (r.dir === "below") v = 1 - v;
        return v;
    }

    /* ── Render: Score Panel (grouped) ── */

    function renderScoreLoading() {
        els.scoreVerdict.textContent = "";
        els.scoreGrid.innerHTML = Array(10)
            .fill('<div class="skeleton skeleton-card"></div>')
            .join("");
    }

    function renderScore(data) {
        state.scoreData = data;
        els.scoreVerdict.textContent = data.verdict;

        const failing = data.properties.filter((p) => !p.passing && !p.context_dependent);
        const passing = data.properties.filter((p) => p.passing || p.context_dependent);
        const ordered = [...failing, ...passing];

        const byCategory = {};
        ordered.forEach((p) => {
            if (!byCategory[p.category]) byCategory[p.category] = [];
            byCategory[p.category].push(p);
        });

        const order = ["Absorption", "Distribution", "Metabolism", "Toxicity"];
        let html = "";
        order.forEach((cat) => {
            const props = byCategory[cat];
            if (!props || props.length === 0) return;
            const desc = CATEGORIES[cat] || "";
            html += `
                <div class="score-group">
                    <h3 class="score-group__title">${esc(cat)}</h3>
                    <p class="score-group__desc">${esc(desc)}</p>
                    <div class="score-grid">
                        ${props
                            .map((p, i) => {
                                let status = "pass";
                                if (p.context_dependent && !p.passing) status = "neutral";
                                else if (!p.passing) status = "fail";
                                const delay = i * 0.04;
                                return `
                                <div class="score-card score-card--${status}" style="animation-delay: ${delay}s">
                                    <div class="score-card__top">
                                        <div class="score-card__indicator"></div>
                                        <span class="score-card__name">${esc(p.name)}</span>
                                        <span class="score-card__value">${fmtValue(p.value)}</span>
                                    </div>
                                    <div class="score-card__label">${esc(p.label)}</div>
                                    <div class="score-card__explanation">${esc(p.explanation)}</div>
                                </div>`;
                            })
                            .join("")}
                    </div>
                </div>`;
        });

        els.scoreGrid.innerHTML = html || '<div class="score-group"><div class="score-grid"></div></div>';

        updateViewerSection(!!state.scoreData);
        if (state.scoreData) populateViewerSelect();
    }

    /* ── Render: Tweak Panel (with radar + viewer hook) ── */

    function renderTweakLoading() {
        state.radarCharts.forEach((c) => c && c.destroy && c.destroy());
        state.radarCharts = [];
        els.tweakList.innerHTML = `
            <div class="computing">
                <div class="computing__dots">
                    <div class="computing__dot"></div>
                    <div class="computing__dot"></div>
                    <div class="computing__dot"></div>
                </div>
                <span class="computing__text">Computing structural suggestions… this may take 10–20 seconds</span>
            </div>`;
    }

    function renderTweaks(data) {
        state.tweakData = data;
        state.radarCharts.forEach((c) => c && c.destroy && c.destroy());
        state.radarCharts = [];

        if (!data.tweaks || data.tweaks.length === 0) {
            els.tweakList.innerHTML = `
                <div class="no-tweaks">
                    <div class="no-tweaks__icon">✓</div>
                    <div class="no-tweaks__text">${esc(data.message || "No improvements needed - clean ADMET profile")}</div>
                </div>`;
            updateViewerSection(!!state.scoreData);
            if (state.scoreData) populateViewerSelect();
            return;
        }

        els.tweakList.innerHTML = data.tweaks
            .map((t, i) => {
                const delay = i * 0.1;
                const changesHtml = (t.improved_properties || [])
                    .map(
                        (prop) => `
                    <div class="tweak-card__prop-row">
                        <span class="tweak-card__prop-name">${esc(prop.name)}</span>
                        <span class="tweak-card__before">${fmtValue(prop.before)}</span>
                        <span class="tweak-card__arrow">→</span>
                        <span class="tweak-card__after">${fmtValue(prop.after)}</span>
                        ${prop.fixed ? '<span class="tweak-card__fixed-badge">Fixed</span>' : ""}
                    </div>`
                    )
                    .join("");

                const radarId = `radar-tweak-${i}`;
                const hasRadar = t.radar_data && t.radar_data.length > 0;
                let radarHtml = "";
                if (hasRadar && typeof Chart !== "undefined") {
                    radarHtml = `<div class="tweak-card__radar-wrap"><canvas id="${radarId}" aria-label="Radar chart before vs after"></canvas></div>`;
                }

                return `
                <div class="tweak-card" style="animation-delay: ${delay}s" data-tweak-index="${i}">
                    <div class="tweak-card__rank">${t.rank || i + 1}</div>
                    <div class="tweak-card__content">
                        <h3 class="tweak-card__name">${esc(t.transform_name)}</h3>
                        <p class="tweak-card__desc">${esc(t.description)}</p>
                        <div class="tweak-card__changes">${changesHtml}</div>
                        ${radarHtml}
                        <div class="tweak-card__smiles">
                            <div class="tweak-card__smiles-row">
                                <span class="tweak-card__smiles-label">Before</span>
                                <code class="tweak-card__smiles-value">${esc(t.smiles_before)}</code>
                            </div>
                            <div class="tweak-card__smiles-row">
                                <span class="tweak-card__smiles-label">After</span>
                                <code class="tweak-card__smiles-value">${esc(t.smiles_after)}</code>
                            </div>
                        </div>
                        <p class="tweak-card__explanation">${esc(t.explanation)}</p>
                    </div>
                </div>`;
            })
            .join("");

        if (typeof Chart !== "undefined") {
            data.tweaks.forEach((t, i) => {
                if (!t.radar_data || t.radar_data.length === 0) return;
                const canvas = document.getElementById(`radar-tweak-${i}`);
                if (!canvas) return;
                const labels = t.radar_data.map((d) => d.name);
                const beforeNorm = t.radar_data.map((d) => normRadarValue(d.key, d.before));
                const afterNorm = t.radar_data.map((d) => normRadarValue(d.key, d.after));
                const chart = new Chart(canvas, {
                    type: "radar",
                    data: {
                        labels,
                        datasets: [
                            {
                                label: "Before",
                                data: beforeNorm,
                                borderColor: "rgba(255, 69, 58, 0.85)",
                                backgroundColor: "rgba(255, 69, 58, 0.1)",
                                pointBackgroundColor: "rgba(255, 69, 58, 0.9)",
                                pointRadius: 3,
                                borderWidth: 2,
                            },
                            {
                                label: "After",
                                data: afterNorm,
                                borderColor: "rgba(48, 209, 88, 0.85)",
                                backgroundColor: "rgba(48, 209, 88, 0.12)",
                                pointBackgroundColor: "rgba(48, 209, 88, 0.9)",
                                pointRadius: 3,
                                borderWidth: 2,
                            },
                        ],
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            r: {
                                min: 0,
                                max: 1,
                                ticks: { display: false },
                                grid: { color: "rgba(0, 0, 0, 0.06)" },
                                angleLines: { color: "rgba(0, 0, 0, 0.06)" },
                                pointLabels: { font: { size: 11 }, color: "#555568" },
                            },
                        },
                        plugins: {
                            legend: {
                                position: "top",
                                labels: { font: { size: 12 }, padding: 14, usePointStyle: true, pointStyleWidth: 8 },
                            },
                        },
                    },
                });
                state.radarCharts.push(chart);
            });
        }

        updateViewerSection(!!state.scoreData);
        if (state.scoreData) populateViewerSelect();
    }

    function updateViewerSection(show) {
        if (show && state.scoreData) {
            els.viewerSection.classList.remove("hidden");
        } else {
            els.viewerSection.classList.add("hidden");
        }
    }

    /* ── Error ── */

    function showError(message) {
        els.errorContainer.innerHTML = `
            <div class="error-card">
                <div class="error-card__title">Analysis failed</div>
                <div class="error-card__message">${esc(message)}</div>
            </div>`;
    }

    function clearError() {
        els.errorContainer.innerHTML = "";
    }

    /* ── Main flow ── */

    async function analyze(smiles, label) {
        smiles = smiles.trim();
        if (!smiles) return;

        clearError();
        els.results.classList.remove("hidden");
        setLoading(true);
        state.tweakData = null;
        state.inputLabel = label || null;
        if (els.resolvedSmiles) {
            els.resolvedSmiles.classList.add("hidden");
            els.resolvedSmiles.textContent = "";
        }
        renderScoreLoading();
        renderTweakLoading();
        els.viewerSection.classList.add("hidden");

        const scorePromise = api("/score", smiles);
        const tweakPromise = api("/tweaks", smiles);

        scorePromise
            .then((data) => {
                const name = state.inputLabel || data.display_label || data.smiles;
                const isName = name && name !== data.smiles;
                els.input.value = isName ? name : (data.display_label || data.smiles);
                if (data.smiles && els.resolvedSmiles) {
                    els.resolvedSmiles.textContent = data.smiles;
                    els.resolvedSmiles.classList.remove("hidden");
                }
                renderScore(data);
            })
            .catch((err) => {
                showError(err.message);
                els.scoreGrid.innerHTML = "";
                els.scoreVerdict.textContent = "";
            });

        tweakPromise
            .then((data) => {
                const n = (data && data.tweaks) ? data.tweaks.length : 0;
                if (typeof console !== "undefined" && console.log) {
                    console.log("[AtomsADMET] /tweaks response: " + n + " suggestion(s)", data.tweaks ? data.tweaks : data);
                }
                renderTweaks(data);
            })
            .catch((err) => {
                els.tweakList.innerHTML = `
                    <div class="error-card">
                        <div class="error-card__title">Could not compute suggestions</div>
                        <div class="error-card__message">${esc(err.message)}</div>
                    </div>`;
                updateViewerSection(false);
            });

        Promise.allSettled([scorePromise, tweakPromise]).then(() => {
            setLoading(false);
            if (state.scoreData && els.viewerSelect) {
                populateViewerSelect();
            }
        });
    }

    /* ── Helpers ── */

    function setLoading(loading) {
        els.analyzeBtn.disabled = loading;
        els.analyzeBtn.classList.toggle("btn--loading", loading);
        els.input.disabled = loading;
    }

    function fmtValue(value) {
        if (typeof value !== "number") return String(value);
        return value.toFixed(3);
    }

    function esc(str) {
        if (str == null) return "";
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    /* ── Events ── */

    els.analyzeBtn.addEventListener("click", () => analyze(els.input.value, null));
    els.input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") analyze(els.input.value, null);
    });
    els.viewerSelect.addEventListener("change", onViewerSelectChange);

    $$(".preset").forEach((btn) => {
        btn.addEventListener("click", () => {
            const label = btn.dataset.label || btn.textContent.trim();
            els.input.value = label;
            analyze(btn.dataset.smiles, label);
        });
    });
})();
