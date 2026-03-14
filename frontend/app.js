(function () {
    "use strict";

    const $ = (sel) => document.querySelector(sel);
    const $$ = (sel) => document.querySelectorAll(sel);

    const els = {
        input: $("#smiles-input"),
        analyzeBtn: $("#analyze-btn"),
        results: $("#results"),
        scoreGrid: $("#score-grid"),
        scoreVerdict: $("#score-verdict"),
        tweakList: $("#tweak-list"),
        errorContainer: $("#error-container"),
        scoreSection: $("#score-section"),
        tweakSection: $("#tweak-section"),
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

    /* ── Render: Score Panel ── */

    function renderScoreLoading() {
        els.scoreVerdict.textContent = "";
        els.scoreGrid.innerHTML = Array(10)
            .fill('<div class="skeleton skeleton-card"></div>')
            .join("");
    }

    function renderScore(data) {
        els.scoreVerdict.textContent = data.verdict;

        const failing = data.properties.filter((p) => !p.passing && !p.context_dependent);
        const passing = data.properties.filter((p) => p.passing || p.context_dependent);
        const ordered = [...failing, ...passing];

        els.scoreGrid.innerHTML = ordered
            .map((p, i) => {
                let status = "pass";
                if (p.context_dependent && !p.passing) status = "neutral";
                else if (!p.passing) status = "fail";

                const delay = i * 0.04;
                return `
                <div class="score-card score-card--${status}" style="animation-delay: ${delay}s">
                    <div class="score-card__indicator"></div>
                    <div class="score-card__content">
                        <div class="score-card__header">
                            <span class="score-card__name">${esc(p.name)}</span>
                            <span class="score-card__value">${fmtValue(p.value, p.good_direction)}</span>
                        </div>
                        <div class="score-card__label">${esc(p.label)}</div>
                        <div class="score-card__explanation">${esc(p.explanation)}</div>
                    </div>
                </div>`;
            })
            .join("");
    }

    /* ── Render: Tweak Panel ── */

    function renderTweakLoading() {
        els.tweakList.innerHTML = `
            <div class="computing">
                <div class="computing__dots">
                    <div class="computing__dot"></div>
                    <div class="computing__dot"></div>
                    <div class="computing__dot"></div>
                </div>
                <span class="computing__text">Computing structural suggestions&hellip; this may take 10\u201320 seconds</span>
            </div>`;
    }

    function renderTweaks(data) {
        if (!data.tweaks || data.tweaks.length === 0) {
            els.tweakList.innerHTML = `
                <div class="no-tweaks">
                    <div class="no-tweaks__icon">\u2713</div>
                    <div class="no-tweaks__text">${esc(data.message || "No improvements needed \u2014 clean ADMET profile")}</div>
                </div>`;
            return;
        }

        els.tweakList.innerHTML = data.tweaks
            .map((t, i) => {
                const delay = i * 0.1;
                const changesHtml = t.improved_properties
                    .map(
                        (prop) => `
                    <div class="tweak-card__prop-row">
                        <span class="tweak-card__prop-name">${esc(prop.name)}</span>
                        <span class="tweak-card__before">${fmtValue(prop.before, prop.good_direction)}</span>
                        <span class="tweak-card__arrow">\u2192</span>
                        <span class="tweak-card__after">${fmtValue(prop.after, prop.good_direction)}</span>
                        ${prop.fixed ? '<span class="tweak-card__fixed-badge">Fixed</span>' : ""}
                    </div>`
                    )
                    .join("");

                return `
                <div class="tweak-card" style="animation-delay: ${delay}s">
                    <div class="tweak-card__rank">${t.rank || i + 1}</div>
                    <div class="tweak-card__content">
                        <h3 class="tweak-card__name">${esc(t.transform_name)}</h3>
                        <p class="tweak-card__desc">${esc(t.description)}</p>
                        <div class="tweak-card__changes">${changesHtml}</div>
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
    }

    /* ── Render: Error ── */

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

    /* ── Main Flow ── */

    async function analyze(smiles) {
        smiles = smiles.trim();
        if (!smiles) return;

        clearError();
        els.results.classList.remove("hidden");
        setLoading(true);
        renderScoreLoading();
        renderTweakLoading();

        const scorePromise = api("/score", smiles);
        const tweakPromise = api("/tweaks", smiles);

        scorePromise
            .then((data) => {
                if (data.smiles) {
                    els.input.value = data.smiles;
                }
                renderScore(data);
            })
            .catch((err) => {
                showError(err.message);
                els.scoreGrid.innerHTML = "";
                els.scoreVerdict.textContent = "";
            });

        tweakPromise
            .then((data) => renderTweaks(data))
            .catch((err) => {
                els.tweakList.innerHTML = `
                    <div class="error-card">
                        <div class="error-card__title">Could not compute suggestions</div>
                        <div class="error-card__message">${esc(err.message)}</div>
                    </div>`;
            });

        Promise.allSettled([scorePromise, tweakPromise]).then(() =>
            setLoading(false)
        );
    }

    /* ── Helpers ── */

    function setLoading(loading) {
        els.analyzeBtn.disabled = loading;
        els.analyzeBtn.classList.toggle("btn--loading", loading);
        els.input.disabled = loading;
    }

    function fmtValue(value, goodDirection) {
        if (typeof value !== "number") return String(value);
        return value.toFixed(3);
    }

    function esc(str) {
        const div = document.createElement("div");
        div.textContent = str;
        return div.innerHTML;
    }

    /* ── Events ── */

    els.analyzeBtn.addEventListener("click", () => {
        analyze(els.input.value);
    });

    els.input.addEventListener("keydown", (e) => {
        if (e.key === "Enter") analyze(els.input.value);
    });

    $$(".preset").forEach((btn) => {
        btn.addEventListener("click", () => {
            els.input.value = btn.dataset.smiles;
            analyze(btn.dataset.smiles);
        });
    });
})();
