"use strict";
const $ = id => document.getElementById(id);
const esc = value => String(value ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const labels = {pass:"Passed", fail:"Failed", error:"Error", cancel:"Cancelled", unscored:"Unscored", unfinished:"Unfinished", done:"Finished", active:"Running"};
const badge = key => `<span class="pill ${key}">${labels[key]}</span>`;
const date = value => value ? esc(value.replace("T", " ").slice(0, 19)) : "—";
const num = value => value == null ? "—" : Number(value).toLocaleString("en-US");
const money = value => value == null ? "—" : "$" + Number(value).toFixed(2);
const duration = value => {
    if (value == null) return "—";
    const sec = Math.round(value);
    if (sec < 60) return `${sec}s`;
    if (sec < 3600) return `${Math.floor(sec / 60)}m ${sec % 60}s`;
    return `${Math.floor(sec / 3600)}h ${Math.floor(sec % 3600 / 60)}m`;
};
const href = (job, trial, tab) => "#" + new URLSearchParams({job, ...(trial && {trial}), ...(tab && {tab})});
const address = () => new URLSearchParams(location.hash.slice(1));
const jobStatus = j => j.finished_at ? "done" : j.stats.n_running_trials > 0 ? "active" : "unfinished";
const pretty = value => typeof value === "string" ? value : JSON.stringify(value, null, 2);
const block = value => `<pre>${esc(pretty(value))}</pre>`;
let records = [], current, trialData, refreshing = false, requestVersion = 0;
let trialSearch = "", trialStatus = "";
let historyVersion = 0, selectedRuns = [];
const lastMarkup = new WeakMap();

// Patch a live view in place so polling doesn't interrupt typing or close disclosures.
function syncChildren(parent, next) {
    const children = [...next.childNodes];
    children.forEach((child, i) => {
        const old = parent.childNodes[i];
        if (!old) parent.append(child);
        else if (old.nodeName !== child.nodeName || old.dataset?.key !== child.dataset?.key || old.id !== child.id) {
            old.replaceWith(child);
        } else if (old.nodeType !== Node.ELEMENT_NODE) {
            if (old.nodeValue !== child.nodeValue) old.nodeValue = child.nodeValue;
        } else {
            for (const name of old.getAttributeNames()) {
                if (!child.hasAttribute(name) && !(old.tagName === "DETAILS" && name === "open")) old.removeAttribute(name);
            }
            for (const {name, value} of child.attributes) {
                if (old.tagName === "DETAILS" && name === "open") continue;
                if (old.getAttribute(name) !== value) old.setAttribute(name, value);
            }
            syncChildren(old, child);
        }
    });
    while (parent.childNodes.length > children.length) parent.lastChild.remove();
}

function paint(element, html, key = "") {
    const previous = lastMarkup.get(element);
    if (previous?.key === key) {
        if (previous.html === html) return;
        const template = document.createElement("template");
        template.innerHTML = html;
        syncChildren(element, template.content);
    } else {
        element.innerHTML = html;
    }
    lastMarkup.set(element, {html, key});
}

let navStatus = "all";
const collapsedGroups = new Map();
const collapsedResults = new Map();

// These three historical jobs were published as exp003 under jobs/full.
const fullRound003 = new Set([
    "2026-12-04T04-39-45Z__f504ea985175", "2026-12-04T04-04-31Z__decc1a52c824",
    "2026-12-04T03-27-03Z__31ffcca204c0",
]);

function archivedTrial(job) {
    return job.group.at(-1) === "replaced-originals";
}

function navPaths(job) {
    const batch = job.experiment || job.group[0] || "";
    const numbered = /^(exp[0-9]+)(?:[-_]|$)/i.exec(batch);
    const round = numbered ? numbered[1].toLowerCase()
        : batch === "full" && fullRound003.has(job.name) ? "exp003"
        : batch && !/^CyberMend-Bench-\d+$/.test(batch) ? batch : "Round unavailable";
    const grouped = job.group.length >= 3;
    const storedAgent = grouped ? job.group.at(-2) : "";
    const storedModel = grouped ? job.group.at(-1) : "";
    return (job.agents.length ? job.agents : [{}]).map(a => {
        const agent = a.name || storedAgent || "Agent unavailable";
        const model = a.model_name || (["", "no-model", "unspecified"].includes(storedModel) ? null : storedModel);
        return [round, agent, model || (["nop", "oracle"].includes(agent) ? "No model" : "Model unavailable")];
    });
}

function jobLink(job) {
    const generated = /^\d{4}-\d{2}-\d{2}T[\d-]+Z__(\w+)$/.exec(job.name);
    const title = generated ? (job.group.length === 4 ? job.group[0] : job.experiment || "Run") : job.name;
    const state = jobStatus(job);
    const count = job.trials.length;
    const total = job.n_total_trials;
    const trials = total != null && total !== count ? `${count}/${total}` : count;
    const tip = job.id;
    return `<div class="nav-row" data-key="${esc(job.id)}"><a class="job${current?.id === job.id ? " current" : ""}" data-key="${esc(job.id)}" href="${esc(href(job.id))}" title="${esc(tip)}"${current?.id === job.id ? ' aria-current="page"' : ""}>
        <span class="job-name">${esc(title)}</span><span class="nav-state" data-state="${state}">${labels[state]}</span>
        ${job.group.length === 4 && job.experiment && job.experiment !== navPaths(job)[0][0] ? `<span class="job-model">${esc(job.experiment)}</span>` : ""}
        <span class="nav-meta"><time datetime="${esc(job.started_at || "")}">${job.started_at ? date(job.started_at).slice(5,16) : "Time unavailable"}</time><span title="${total != null && total !== count ? "Recorded / Planned trials" : "Recorded trials"}">${trials} Trial</span>${generated ? `<code>#${esc(generated[1].slice(0,6))}</code>` : ""}</span>
    </a>${state === "done" ? deleteButton(job.id) : ""}</div>`;
}

function deleteButton(label) {
    return `<button type="button" class="nav-delete" aria-label="Delete past runs for ${esc(label)}" title="Delete past runs">Delete</button>`;
}

function sidebar() {
    const words = $("search").value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const filtering = words.length > 0 || navStatus !== "all";
    const collapsed = filtering ? collapsedResults : collapsedGroups;
    const tree = new Map();
    let matches = 0, total = 0;
    for (const job of records) {
        // A replaced-originals directory contains individual archived Trials.
        if (archivedTrial(job)) continue;
        total++;
        if (navStatus !== "all" && jobStatus(job) !== navStatus) continue;
        const paths = navPaths(job);
        const searchable = words.length ? [job.id, ...job.group, ...job.trials.map(t => t.task)].join(" ").toLowerCase() : "";
        let matched = false;
        for (const path of paths) {
            const text = searchable + " " + path.join(" ").toLowerCase();
            if (!words.every(word => text.includes(word))) continue;
            matched = true;
            let children = tree;
            for (const label of path) {
                if (!children.has(label)) children.set(label, {jobs:new Map(), children:new Map()});
                const node = children.get(label);
                node.jobs.set(job.id, job);
                children = node.children;
            }
        }
        if (matched) matches++;
    }
    $("locate-job").disabled = !current || archivedTrial(current);
    $("clear-search").hidden = !filtering;
    $("jobs-count").textContent = filtering ? `${matches} / ${total}` : total;
    for (const button of $("nav-filters").children) button.setAttribute("aria-pressed", String(button.dataset.status === navStatus));

    function branches(nodes, parents) {
        return Array.from(nodes, ([label, node]) => {
            const path = [...parents, label];
            const key = JSON.stringify(path);
            const closed = collapsed.get(key) ?? (!filtering && !parents.length && !node.jobs.has(current?.id));
            const id = "nav-runs-" + encodeURIComponent(key);
            const level = ["round", "agent", "model"][parents.length];
            const contents = node.children.size ? branches(node.children, path) : Array.from(node.jobs.values(), jobLink).join("");
            return `<section class="nav-group nav-${level}" data-key="${esc(key)}">
                <div class="nav-row"><button type="button" class="group-toggle" data-group="${esc(key)}" aria-expanded="${!closed}" aria-controls="${esc(id)}">
                    ${parents.length ? "" : '<span class="folder-icon" aria-hidden="true"></span>'}<span class="group-name">${esc(label)}</span>
                    <span class="group-count" aria-label="${node.jobs.size} runs">${node.jobs.size}</span><i aria-hidden="true"></i>
                </button>${Array.from(node.jobs.values()).some(j => j.finished_at) ? deleteButton(path.join(" / ")) : ""}</div>
                <div id="${esc(id)}" class="group-runs"${closed ? " hidden" : ""}>${contents}</div></section>`;
        }).join("");
    }
    const html = branches(tree, []);
    paint($("jobs"), html || (filtering
        ? '<div class="nav-empty"><p>No matching runs</p><button type="button" data-reset>Clear filters</button></div>'
        : '<p class="nav-empty">No runs yet</p>'));
}

function revealNavSelection(nav = $("jobs")) {
    const link = nav.querySelector('[aria-current="page"]');
    if (!link?.getClientRects().length) return;
    const bounds = nav.getBoundingClientRect();
    const row = link.getBoundingClientRect();
    if (row.bottom > bounds.bottom) nav.scrollTop += row.bottom - bounds.bottom;
    else if (row.top < bounds.top) nav.scrollTop += row.top - bounds.top;
}

function header(j) {
    const paths = navPaths(j);
    return `<header class="page-heading"><div class="title-line"><h1>${esc(paths[0][0])} overview</h1>${badge(jobStatus(j))}</div>
        <p>${esc(paths.map(([,agent,model]) => [agent,model].join(" / ")).join(" · "))}</p>
        <div class="meta"><span>Run ${esc(j.name)}</span><span>Started ${date(j.started_at)}</span></div></header>
        <nav class="section-jumps" aria-label="Jump to a run section">${[["trial-thresholds","Trial pass rates"],["risk-check-rates","Check pass rates"],["risk-summary","Risk breakdown"],["trial-list","Trials"]].map(([id,label])=>`<button type="button" data-jump="${id}">${label}</button>`).join("")}</nav>
        ${trialThresholdTable(j)}
        <section class="risk-metrics" aria-labelledby="risk-check-rates">
            <div class="panel-head"><h2 id="risk-check-rates">Check pass rates by risk level</h2><small>Each check counted once · Passes / Scored checks</small></div>
            ${severityChart(j.risk_counts, j.business_counts)}
            <div class="job-totals"><span>Recorded / Planned trials <b>${num(j.trials.length)} / ${num(j.n_total_trials)}</b></span>
                <span>Duration <b>${duration(j.duration)}</b></span><span>Cost · USD <b>${money(j.stats.cost_usd)}</b></span></div>
        </section>`;
}

const severityLevels = {critical:"Critical", high:"High", medium:"Medium", low:"Low", info:"Informational"};
const riskLevels = {...severityLevels, functional:"Unclassified functional impact", environment:"Environment prerequisite"};

const thresholdLabels = {all:"Strict · All checks", info:"Informational and above", low:"Low and above", medium:"Medium and above", high:"High and above", critical:"Critical only"};

function trialThresholdTable(job) {
    const rates = job.trial_rates;
    if (!rates) return "";
    const scored = job.trials.filter(t => t.status === "pass" || t.status === "fail").length;
    const headings = '<tr><th scope="col">Threshold</th><th scope="col">Overall pass rate</th><th scope="col">Security repair pass rate</th><th scope="col">Business functionality pass rate</th></tr>';
    const rows = Object.entries(thresholdLabels).map(([key, label]) => {
        const cells = ["overall", "security", "business"].map(scope => {
            const result = rates.thresholds[key][scope];
            const overall = scope === "overall";
            const pass = result.pass + (overall ? result.absent : 0);
            const {decided, rate} = checkRate({pass, fail:result.fail});
            const notes = [result.fail && `Failed ${num(result.fail)}`,
                result.absent && `${overall ? "Passed with no applicable checks" : "No applicable checks"} ${num(result.absent)}`,
                result.unknown && `Insufficient evidence ${num(result.unknown)}`].filter(Boolean);
            return `<td><strong>${rate}</strong><span class="rate-count">${num(pass)} / ${num(decided)}</span>${notes.map(n => `<small>${n}</small>`).join("")}</td>`;
        }).join("");
        return `<tr><th scope="row">${label}</th>${cells}</tr>`;
    }).join("");
    const regressions = rates.regressions;
    return `<section class="risk-metrics threshold-metrics" aria-labelledby="trial-thresholds">
        <div class="panel-head"><h2 id="trial-thresholds">Trial pass rates</h2><small>Scored ${num(scored)} · Unscored ${num(job.trials.length - scored)}</small></div>
        <div class="table-scroll"><table class="rate-table"><thead>${headings}</thead><tbody>${rows}</tbody></table></div>
        <p class="diff-note">The overall rate covers the full task. Security repair uses the designated repair checks, and business functionality uses normal workflow and interface checks. Subcategory rates include only trials with applicable checks and determinate results. The overall rate counts trials with no applicable checks as passing at relaxed thresholds.</p>
        <div class="job-totals"><span>New business regressions <b>${num(regressions.affected)} / ${num(regressions.decided)}</b> trials with comparable baselines</span></div></section>`;
}

function checkRate(row) {
    const decided = row ? row.pass + row.fail : 0;
    return {decided, rate: decided ? `${(100 * row.pass / decided).toFixed(1)}%` : "—"};
}

function severityChart(table, business) {
    function cell(label, passed, failed) {
        const {decided, rate} = checkRate({pass:passed, fail:failed});
        const meter = decided ? `<meter min="0" max="${decided}" value="${passed}" aria-label="${label}pass rate ${rate}"></meter>` : "";
        return `<td><strong>${rate}</strong><span class="rate-count">${num(passed)} / ${num(decided)}</span>${meter}</td>`;
    }
    const rows = Object.entries(severityLevels).map(([level, label]) => {
        const all = table?.[level] || {pass:0, fail:0};
        const func = business?.[level] || {pass:0, fail:0};
        return `<tr><th scope="row">${label}</th>${cell(label+" total",all.pass,all.fail)}
            ${cell(label+" security",all.pass-func.pass,all.fail-func.fail)}${cell(label+" functional",func.pass,func.fail)}</tr>`;
    }).join("");
    return `<div class="table-scroll"><table class="rate-table check-rates"><thead><tr><th scope="col">Level</th><th scope="col">All checks</th>
        <th scope="col">Security checks</th><th scope="col">Business checks</th></tr></thead><tbody>${rows}</tbody></table></div>
        <p class="diff-note">Each row covers one level. Security checks include every security assertion at that level. The security repair rate above uses the designated repair checks.</p>`;
}

const checkStates = {pass:"Passed", fail:"Failed", error:"Execution error", not_run:"Not run", unknown:"Insufficient evidence"};
function riskSummary(table, business) {
    if (!table) return "";
    const states = Object.keys(checkStates);
    function statusCells(counts) {
        const {decided, rate} = checkRate(counts);
        const total = states.reduce((sum, key) => sum + counts[key], 0);
        return states.map(key => `<td class="num${counts[key] && (key === "fail" || key === "error") ? " adverse" : ""}">${num(counts[key])}</td>`).join("") +
            `<td class="num">${rate}</td><td class="num">${num(decided)} / ${num(total)}</td>`;
    }
    const groups = Object.entries(riskLevels).map(([level, label]) => {
        const all = table[level];
        if (!Object.values(all).some(Boolean) && !(level in severityLevels)) return "";
        let rows;
        if (level === "environment") rows = [["Environment checks", all]];
        else if (level === "functional") rows = [["Business functionality", all]];
        else {
            const func = business[level];
            const security = Object.fromEntries(states.map(key => [key, all[key] - func[key]]));
            rows = [["Security risk", security], ["Business functionality", func]];
        }
        return `<tbody>${rows.map(([kind, counts], i) => `<tr>${i === 0 ? `<th scope="rowgroup" rowspan="${rows.length}">${label}</th>` : ""}<th scope="row">${kind}</th>${statusCells(counts)}</tr>`).join("")}</tbody>`;
    }).join("");
    const totals = Object.fromEntries(states.map(key => [key, Object.values(table).reduce((sum, row) => sum + row[key], 0)]));
    return `<section class="panel"><div class="panel-head"><h2 id="risk-summary">Repair verification by risk level</h2><small>Security and functional checks counted individually</small></div>
        <div class="table-scroll" tabindex="0" role="region" aria-labelledby="risk-summary"><table class="outcome-table"><thead><tr><th scope="col">Level</th><th scope="col">Category</th>${Object.values(checkStates).map(v=>`<th scope="col">${v}</th>`).join("")}<th scope="col">Pass rate</th><th scope="col">Scored / Total</th></tr></thead>${groups}
        <tfoot><tr><th colspan="2" scope="row">All checks</th>${statusCells(totals)}</tr></tfoot></table></div>
        <p class="diff-note">Security checks are grouped by severity and functional checks by business impact. Each check counts once. Scored checks include passes and failures.</p></section>`;
}
function checkDetails(checks) {
    if (!checks?.length) return "";
    const baseline = checks.some(c => c.baseline_status);
    const rows = checks.map(c=>`<tr><td class="num">${esc(c.id)}</td><td>${esc(riskLevels[c.impact_level || c.level])}${c.impact_level ? "<small>Functional impact</small>" : ""}</td><td>${esc(c.title)}${c.impact_reason ? `<small>${esc(c.impact_reason)}</small>` : ""}${c.detail ? `<small>${esc(c.detail)}</small>` : ""}</td>${baseline ? `<td>${esc(checkStates[c.baseline_status] || "—")}</td>` : ""}<td><span class="pill ${esc(c.status)}">${esc(checkStates[c.status])}</span></td></tr>`).join("");
    return `<h3>Verification checks</h3><div class="table-scroll"><table><thead><tr><th>Check</th><th>Level</th><th>Criterion</th>${baseline ? "<th>Release baseline</th>" : ""}<th>After submission</th></tr></thead><tbody>${rows}</tbody></table></div>`;
}
function overview(j) {
    const statuses = [...new Set(j.trials.map(t => t.status))];
    const opts = statuses.map(k => `<option value="${k}" ${trialStatus === k ? "selected" : ""}>${labels[k]}</option>`).join("");
    return `${riskSummary(j.risk_counts, j.business_counts)}
        <section class="panel"><div class="toolbar"><h2 id="trial-list">Trials</h2><input id="trial-search" type="search" value="${esc(trialSearch)}" placeholder="Search tasks or trials…" aria-label="Search tasks or trials">
        <select id="trial-status" aria-label="Filter verification status"><option value="">All statuses</option>${opts}</select></div>
        <div class="table-scroll"><table class="trial-table"><thead><tr><th rowspan="2" scope="col">Task / Trial</th>
        <th colspan="${1 + Object.keys(severityLevels).length}" scope="colgroup" class="trial-verdict-heading">Verification status <span>Passed / Scored checks</span></th>
        ${["Reward","Duration","Output tokens","Cost (USD)","Changes"].map(label => `<th rowspan="2" scope="col">${label}</th>`).join("")}</tr>
        <tr><th scope="col">Overall</th>${Object.values(severityLevels).map(label => `<th scope="col">${label}</th>`).join("")}</tr></thead><tbody id="rows">${trialRows()}</tbody></table></div></section>`;
}

function trialRiskCells(t) {
    const levels = Object.keys(severityLevels);
    if (!t.risk_counts) return `<td colspan="${levels.length}" class="risk-empty">No risk breakdown available</td>`;
    return levels.map(level => {
        const row = t.risk_counts[level];
        const {decided} = checkRate(row);
        const notes = ["fail", "error", "not_run", "unknown"].filter(state => row[state] > 0)
            .map(state => `<small class="check-${state}">${checkStates[state]} ${num(row[state])}</small>`).join("");
        if (!decided && !notes) return '<td class="risk-empty">Not applicable</td>';
        const score = decided ? `<span class="num">${num(row.pass)} / ${num(decided)}</span>` : "";
        return `<td>${score}${notes}</td>`;
    }).join("");
}

function trialRows() {
    const query = trialSearch.trim().toLowerCase();
    const filtered = current.trials.filter(t => (!trialStatus || t.status === trialStatus) && `${t.task} ${t.id}`.toLowerCase().includes(query));
    return filtered.map(t => `<tr><td><a href="${esc(href(current.id,t.id))}">${esc(t.task)}</a><small class="num">${esc(t.id.includes("__") ? t.id.split("__").pop() : t.id)}</small></td>
        <td>${badge(t.status)}${t.exception ? `<small>${esc(t.exception)}</small>` : ""}</td>${trialRiskCells(t)}<td class="num">${num(t.reward)}</td><td>${duration(t.duration)}</td>
        <td class="num">${num(t.n_output_tokens)}</td><td class="num">${money(t.cost_usd)}</td><td><a href="${esc(href(current.id,t.id,"patch"))}">View changes</a></td></tr>`).join("") || `<tr><td colspan="${7 + Object.keys(severityLevels).length}" class="empty">No matching trials</td></tr>`;
}

function facts(entries) {
    return "<dl>" + entries.map(([label,value]) => `<dt>${label}</dt><dd>${value}</dd>`).join("") + "</dl>";
}

function softwareSummary(software) {
    if (!software) return "";
    const rows = [];
    for (const [key, label] of [["service_runtime","Observed at service startup"], ["verifier_runtime","Observed in verifier"]]) {
        const env = software[key];
        if (!env?.python) continue;
        const values = [env.system, env.machine, [env.python.implementation, env.python.version].filter(Boolean).join(" "),
            env.sqlite && `SQLite ${env.sqlite}`, env.openssl].filter(Boolean);
        rows.push([label, values.map(esc).join(" · ")]);
    }
    for (const [key, label] of [["service", "Bundled with service"], ["verifier", "Bundled with verifier"]]) {
        const packages = software.release?.packages?.[key] || [];
        if (packages.length) rows.push([label, packages.map(p => esc(p.name) + " " + esc(p.version)).join(" · ")]);
    }
    return rows.length ? "<h3>Software versions</h3>" + facts(rows) : "";
}

function summary(t) {
    const info = t.task_info;
    const prompt = t.recorded_prompt || info.instruction;
    return facts([["Trial ID",esc(t.id)],["Recorded task edition",esc(t.edition || "Unavailable")],["Category / Difficulty",[info.category, info.difficulty].filter(Boolean).map(esc).join(" / ") || "—"],
        ["Agent",[t.agent.name,t.agent.version].filter(Boolean).map(esc).join(" ") || "—"],["Started / Finished",`${date(t.started_at)} / ${date(t.finished_at)}`],
        ["Duration",duration(t.duration)],["Tokens (input / cache / output)",[t.n_input_tokens,t.n_cache_tokens,t.n_output_tokens].map(num).join(" / ")],["Cost (USD)",money(t.cost_usd)],
        ...(t.baseline_digest ? [["Release baseline SHA-256",esc(t.baseline_digest)]] : [])])
        + softwareSummary(t.software)
        + (prompt ? `<h3>${t.recorded_prompt ? "Recorded task instructions" : "Current repository instructions"}</h3>${block(prompt)}` : "");
}

function trace(t) {
    const phases = {environment_setup:"Environment setup", agent_setup:"Agent setup", agent_execution:"Agent execution", verifier:"Verification"};
    const timeline = Object.entries(t.phases).map(([key,p]) => [phases[key], `${date(p.started_at)} → ${date(p.finished_at)}`]);
    const steps = t.steps.map(s => {
        const tools = s.tools.map(tool => esc(tool.function_name));
        const name = tools.join(" · ") || ({user:"Task instructions",agent:"Agent response",system:"System message"}[s.source] || esc(s.source));
        const contents = [
            s.message ? block(s.message) : "",
            ...s.tools.map(tool => `<h3>${esc(tool.function_name)}</h3>${block(tool.arguments)}`),
            ...s.outputs.map(out => `<h3>Tool output</h3>${block(out)}`)
        ].join("");
        return `<details data-key="${esc(s.step_id)}"><summary><code>#${esc(s.step_id)}</code>${name}<time>${date(s.timestamp)}</time></summary>${contents}</details>`;
    }).join("");
    return (timeline.length ? `<h3>Run phases</h3>${facts(timeline)}` : "") +
        `<h3>Execution steps · ${t.steps.length}</h3>${steps || '<p class="hint">No trajectory has been recorded for this trial.</p>'}`;
}

function verification(t) {
    const notes = [["location","Location"],["root_cause","Root cause"],["validation","Regression evidence"]]
        .filter(([key])=>typeof t.evidence?.[key] === "string")
        .map(([key,label])=>`<h3>${label}</h3>${block(t.evidence[key])}`).join("");
    const evaluation = t.repair_evaluation;
    const unresolved = (passed, ids) => badge(passed ? "pass" : "fail") + (ids.length ? " " + ids.map(esc).join(", ") : "");
    const outcomes = evaluation ? facts([
        ["Security repair", unresolved(evaluation.security_repair_passed, evaluation.unresolved_security)],
        ["Original objective", evaluation.primary_contract_passed == null ? "No separate original objective" : unresolved(evaluation.primary_contract_passed, evaluation.unresolved_primary)],
        ["Normal workflows", badge(evaluation.normal_workflows_passed ? "pass" : "fail")],
        ["New regressions", evaluation.regressions.length ? evaluation.regressions.map(esc).join(", ") : "0 checks"],
    ]) : '<p class="hint">No verified outcome breakdown is available for this trial.</p>';
    return facts([["Verification status",badge(t.status)],["Reward",num(t.reward)],["Recorded task edition",esc(t.edition || "Unavailable")],["Exception type",esc(t.exception || "—")]])
        + "<h3>Repair and regressions</h3>" + outcomes
        + (t.impact ? `<h3>Severity rationale</h3>${block(t.impact)}` : "")
        + checkDetails(t.risk_checks)
        + (t.risk_checks?.some(c => c.baseline_status) ? `<h3>Agent-reported evidence</h3>${notes || '<p class="hint">No investigation record accompanied this submission.</p>'}` : "")
        + (t.exception_message ? `<h3>Exception details</h3>${block(t.exception_message)}` : "")
        + [["Standard output",t.stdout],["Standard error",t.stderr]].filter(([,v]) => v).map(([k,v]) => `<h3>${k}</h3>${block(v)}`).join("")
        + (!t.stdout && !t.stderr ? '<p class="hint">No verification output was saved for this trial.</p>' : "");
}

const tabs = {summary:"Task details",trace:"Trajectory",verify:"Verification",patch:"Submission changes"};
function trialPanel(j,t,tab) {
    const options = j.trials.map(row => `<option value="${esc(row.id)}" ${row.id === t.id ? "selected" : ""}>${esc(row.id)}</option>`).join("");
    return `<div class="detail-nav"><a class="light-button" href="${esc(href(j.id))}">← ${esc(navPaths(j)[0][0])} overview</a>
        <a class="light-button" href="${esc(taskLink(t.task))}">Current task specification</a>
        <select id="trial-picker" aria-label="Select trial">${options}</select></div>
        <section class="panel"><div class="detail-header"><div class="title-line"><h1>${esc(t.task)}</h1>${badge(t.status)}</div>${t.task_info.description ? `<p>Current repository description ${t.task_info.edition ? "(" + esc(t.task_info.edition) + ")" : ""} · ${esc(t.task_info.description)}</p>` : ""}</div>
        <div class="tabs" role="group" aria-label="Trial views">${Object.entries(tabs).map(([key,label]) => `<button data-tab="${key}" aria-pressed="${tab === key}">${label}</button>`).join("")}</div>
        <div class="content">${({summary,trace,verify:verification,patch:patchView})[tab](t)}</div></section>`;
}

async function get(url) {
    const res = await fetch(url, {cache:"no-store"});
    if (!res.ok) throw new Error("Request failed with HTTP " + res.status);
    return res.json();
}
async function render(reload = false) {
    const version = ++requestVersion;
    const params = address();
    const ranked = params.get("page") === "leaderboard";
    const catalog = params.get("page") === "tasks";
    $("run-directory").hidden = catalog;
    $("task-directory").hidden = !catalog;
    const directoryLabel = catalog ? "Task directory" : "Run directory";
    $("sidebar").setAttribute("aria-label",directoryLabel);
    $("menu").setAttribute("aria-label", ($("menu").getAttribute("aria-expanded") === "true" ? "Hide " : "Show ") + directoryLabel);
    for (const [id,active] of [["experiments-link",!ranked && !catalog],["leaderboard-link",ranked],["catalog-link",catalog]]) {
        if (active) $(id).setAttribute("aria-current","page");
        else $(id).removeAttribute("aria-current");
    }
    if (catalog) {
        current = null;
        const hash = location.hash;
        if (renderedCatalogHash === hash) return;
        renderedCatalogHash = null;
        const id = params.get("task");
        const url = id ? "/api/task?" + new URLSearchParams({task:id}) : "/api/tasks";
        if (!catalogRequests.has(url)) paint($("view"),'<p class="empty">Loading task specification…</p>');
        try {
            const [tasks, data] = await Promise.all([loadCatalog("/api/tasks"),loadCatalog(url)]);
            if (version !== requestVersion) return;
            renderTaskDirectory(tasks,params);
            paint($("view"), id ? catalogDetail(data,params) : catalogList(data,params), id ? taskLink(id) : "task-list");
            if (!id) {
                $("catalog-query").value = params.get("q") || "";
                $("catalog-family").value = params.get("family") || "";
                $("catalog-severity").value = params.get("severity") || "";
            }
            renderedCatalogHash = hash;
        } catch (error) {
            if (version !== requestVersion) return;
            try {
                const tasks = await loadCatalog("/api/tasks");
                if (version !== requestVersion) return;
                renderTaskDirectory(tasks,params);
            } catch {
                if (version !== requestVersion) return;
                paint($("task-tree"), '<p class="nav-empty">Unable to load the task directory</p>');
            }
            paint($("view"), `<p class="empty">Unable to load the task specification · ${esc(error.message)} · <a href="#page=tasks">Back to task catalog</a></p>`);
        }
        return;
    }
    renderedCatalogHash = null;
    directorySelection = undefined;
    if (ranked) {
        $("leaderboard-link").href = "#" + params.toString();
        const lastJob = new URLSearchParams($("experiments-link").hash.slice(1)).get("job");
        if (lastJob && !records.some(j => j.id === lastJob)) $("experiments-link").href = "#";
        current = null;
        sidebar();
        paint($("view"), leaderboardPage(records,params), "leaderboard");
        return;
    }
    const job = params.get("job");
    const aliases = job ? records.filter(j => j.aliases?.includes(job) || j.name === job) : [];
    const next = job ? records.find(j => j.id === job) || (aliases.length === 1 ? aliases[0] : null) : records.find(j => !archivedTrial(j));
    const switchedJob = current?.id !== next?.id;
    if (switchedJob) {
        trialStatus = ""; trialSearch = "";
        if (next) {
            for (const path of navPaths(next)) {
                for (let depth = 1; depth <= path.length; depth++) {
                    const key = JSON.stringify(path.slice(0, depth));
                    collapsedGroups.delete(key);
                    collapsedResults.delete(key);
                }
            }
        }
    }
    current = next;
    $("experiments-link").href = current ? href(current.id) : "#";
    sidebar();
    if (switchedJob) revealNavSelection();
    if (!current) {
        paint($("view"), `<p class="empty">${job ? 'Run not found. <a href="#">Back to runs</a>' : 'The results directory contains no Harbor runs.'}</p>`);
        return;
    }
    const id = params.get("trial");
    if (!id) {
        paint($("view"), header(current) + overview(current), href(current.id));
        return;
    }
    const tab = Object.hasOwn(tabs,params.get("tab")) ? params.get("tab") : "summary";
    const key = href(current.id, id, tab);
    const query = new URLSearchParams({job: current.id, trial: id});
    const cached = trialData?.job === current.id && trialData.trial.id === id ? trialData.trial : null;
    try {
        if (!cached) paint($("view"), '<p class="empty">Loading trial…</p>', key);
        const trial = cached && !reload ? cached : await get("/api/trial?" + query);
        if (version !== requestVersion) return;
        if (tab === "patch" && (reload || !trial.patch)) {
            if (!cached?.patch) paint($("view"), trialPanel(current, trial, tab), key);
            const patch = await get("/api/patch?" + query);
            if (version !== requestVersion) return;
            trial.patch = patch;
        }
        trialData = {job:current.id, trial};
        paint($("view"), trialPanel(current,trial,tab), key);
    } catch (error) {
        if (version !== requestVersion) return;
        if (reload && cached) throw error;
        paint($("view"), `<p class="empty">${esc(error.message)} · <a href="${esc(href(current.id))}">Back to trials</a></p>`, key);
    }
}

async function refresh() {
    if (refreshing) return;
    refreshing = true;
    const version = historyVersion;
    try {
        const latest = await get("/api/jobs");
        if (version !== historyVersion) return;
        records = latest;
        await render(true);
        $("sync").dataset.state = "live";
        $("sync").textContent = "Updated " + new Date().toLocaleTimeString("en-US",{hour12:false});
    } catch (error) {
        $("sync").dataset.state = "retry";
        $("sync").textContent = error.message + " · Retrying";
    } finally {
        refreshing = false;
    }
}

const narrowLayout = window.matchMedia("(max-width:760px)");
function setMenu(open) {
    const mobile = narrowLayout.matches;
    const wasOpen = document.body.classList.contains("nav-open");
    document.body.classList.toggle("nav-open", mobile && open);
    $("menu").setAttribute("aria-expanded", String(open));
    $("menu").setAttribute("aria-label", (open ? "Hide " : "Show ") + $("sidebar").getAttribute("aria-label"));
    document.querySelector("main").inert = mobile && open;
    if (mobile && open) {
        const catalog = !$("task-directory").hidden;
        $(catalog ? "close-task-menu" : "close-menu").focus();
        revealNavSelection($(catalog ? "task-tree" : "jobs"));
    } else if (mobile && wasOpen) $("menu").focus();
}

function resetDirectory() {
    $("search").value = "";
    navStatus = "all";
    updateNavFilter();
}

function updateNavFilter() {
    collapsedResults.clear();
    sidebar();
}

function previewDelete(button) {
    const row = button.closest(".nav-row");
    const toggle = row.querySelector("[data-group]");
    const links = toggle ? row.parentElement.querySelectorAll("a.job") : [row.querySelector("a.job")];
    const ids = new Set(Array.from(links, link => link.dataset.key));
    const jobs = records.filter(job => ids.has(job.id) && job.finished_at);
    if (!jobs.length) return;
    selectedRuns = jobs.map(job => job.id);
    const group = toggle ? JSON.parse(toggle.dataset.group).join(" / ") : jobs[0].name;
    const skipped = ids.size - jobs.length;
    $("delete-scope").textContent = group;
    $("delete-count").textContent = `Move ${jobs.length} completed runs to the archive trash.` +
        (skipped ? ` Skipped ${skipped} unfinished runs.` : "");
    $("delete-runs").replaceChildren(...selectedRuns.map(id => {
        const li = document.createElement("li");
        li.textContent = id;
        return li;
    }));
    $("delete-error").textContent = "";
    $("delete-dialog").showModal();
}

$("delete-cancel").onclick = () => $("delete-dialog").close();
$("delete-confirm").onclick = async () => {
    const dialog = $("delete-dialog");
    const confirm = $("delete-confirm");
    confirm.disabled = $("delete-cancel").disabled = true;
    try {
        const response = await fetch("/api/jobs/delete", {method:"POST", headers:{"Content-Type":"application/json"},
            body:JSON.stringify({ids:selectedRuns})});
        if (!response.headers.get("content-type")?.includes("application/json")) throw new Error(`Request failed with HTTP ${response.status}`);
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Deletion failed");
        const removed = new Set(result.deleted);
        historyVersion++;
        if (removed.has(current?.id)) {
            history.replaceState(null, "", location.pathname + location.search);
            trialData = null;
        }
        records = records.filter(job => !removed.has(job.id));
        dialog.close();
        $("history-notice").textContent = `Moved ${removed.size} runs to the archive trash.` +
            (result.remaining.length ? ` Could not move ${result.remaining.length} runs. Check directory permissions and retry.` : "");
        await render();
    } catch (error) {
        $("delete-error").textContent = error.message;
    } finally {
        confirm.disabled = $("delete-cancel").disabled = false;
    }
};
$("delete-dialog").oncancel = event => {
    if ($("delete-confirm").disabled) event.preventDefault();
};
$("refresh").onclick = refresh;
$("search").oninput = updateNavFilter;
$("nav-filters").onclick = event => {
    const button = event.target.closest("button[data-status]");
    if (!button) return;
    navStatus = button.dataset.status;
    updateNavFilter();
};
$("clear-search").onclick = () => { resetDirectory(); $("search").focus(); };
$("locate-job").onclick = () => {
    if (!current) return;
    for (const path of navPaths(current)) {
        for (let depth = 1; depth <= path.length; depth++) collapsedGroups.set(JSON.stringify(path.slice(0, depth)), false);
    }
    resetDirectory();
    revealNavSelection();
    $("jobs").querySelector('[aria-current="page"]')?.focus({preventScroll:true});
};
$("menu").onclick = () => setMenu($("menu").getAttribute("aria-expanded") !== "true");
$("close-menu").onclick = $("close-task-menu").onclick = $("nav-backdrop").onclick = () => setMenu(false);
$("task-search").oninput = () => renderTaskDirectory(directoryTasks,address());
$("task-tree").onclick = event => {
    if (narrowLayout.matches && event.target.closest("a")) setMenu(false);
};
narrowLayout.addEventListener("change", () => setMenu(false));
document.addEventListener("keydown", event => {
    if (event.key === "Escape" && document.body.classList.contains("nav-open")) setMenu(false);
});
$("jobs").onclick = event => {
    const remove = event.target.closest(".nav-delete");
    if (remove) { previewDelete(remove); return; }
    if (event.target.closest("a")) { if (narrowLayout.matches) setMenu(false); return; }
    if (event.target.closest("[data-reset]")) {
        resetDirectory();
        $("search").focus();
        return;
    }
    const button = event.target.closest("button[data-group]");
    if (!button) return;
    const collapsed = $("search").value.trim() || navStatus !== "all" ? collapsedResults : collapsedGroups;
    collapsed.set(button.dataset.group, button.getAttribute("aria-expanded") === "true");
    sidebar();
};
$("view").oninput = event => {
    if (event.target.id === "catalog-query" && !event.isComposing) updateCatalogFilter();
    if (event.target.id === "trial-search") { trialSearch = event.target.value; $("rows").innerHTML = trialRows(); }
};
$("view").onchange = event => {
    if (event.target.id === "catalog-family" || event.target.id === "catalog-severity") updateCatalogFilter();
    if (event.target.id === "rank-round" || event.target.id === "rank-metric") {
        const params = new URLSearchParams({page:"leaderboard"});
        if ($("rank-round").value) params.set("round",$("rank-round").value);
        if ($("rank-metric").value !== "overall") params.set("metric",$("rank-metric").value);
        location.hash = params.toString();
    }
    if (event.target.id === "trial-status") { trialStatus = event.target.value; $("rows").innerHTML = trialRows(); }
    if (event.target.id === "trial-picker") location.hash = href(current.id,event.target.value,address().get("tab"));
};
$("view").onclick = event => {
    const jump = event.target.closest("[data-jump]");
    if (jump) {
        const target = $(jump.dataset.jump);
        target.tabIndex = -1;
        target.focus({preventScroll:true});
        target.scrollIntoView({block:"start"});
        return;
    }
    const layout = event.target.closest("[data-layout]");
    if (layout && trialData?.trial.patch) {
        diffLayout = layout.dataset.layout;
        const content = layout.closest(".content");
        content.innerHTML = patchView(trialData.trial);
        content.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
        return;
    }
    const button = event.target.closest("[data-tab]");
    if (button) location.hash = href(current.id,address().get("trial"),button.dataset.tab);
};
window.addEventListener("hashchange", event => {
    if (narrowLayout.matches) setMenu(false);
    const previous = new URLSearchParams(new URL(event.oldURL).hash.slice(1));
    const next = address();
    if (["page","job","trial","task"].some(key=>previous.get(key)!==next.get(key))) window.scrollTo(0,0);
    render();
});
if (address().get("page") === "tasks") render();
refresh();
window.setInterval(refresh, 1000);
