"use strict";

const catalogRequests = new Map();
let renderedCatalogHash;
let directoryTasks = [];
let directorySelection;
const catalogSuites = {unit:"Functional components", boundary:"Component security boundaries", http:"Business interfaces", service_boundary:"Service security boundaries"};
const catalogProtocols = {http:"HTTP", graphql:"GraphQL", websocket:"WebSocket"};

function taskLink(id, filters = new URLSearchParams()) {
    const params = new URLSearchParams({page:"tasks"});
    for (const key of ["q","family","severity"]) if (filters.get(key)) params.set(key,filters.get(key));
    if (id) params.set("task",id);
    return "#" + params;
}

function loadCatalog(url) {
    if (!catalogRequests.has(url)) {
        catalogRequests.set(url,get(url).catch(error => { catalogRequests.delete(url); throw error; }));
    }
    return catalogRequests.get(url);
}

function renderTaskDirectory(tasks, params) {
    directoryTasks = tasks;
    const selected = params.get("task");
    const changed = selected !== directorySelection;
    directorySelection = selected;
    const input = $("task-search");
    const searchable = t => [t.id,t.title,t.family].join(" ").toLowerCase();
    let words = input.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
    const active = changed && tasks.find(t=>t.id === selected);
    if (active && !words.every(w=>searchable(active).includes(w))) {
        input.value = "";
        words = [];
    }
    const groups = new Map();
    let count = 0;
    for (const task of tasks) {
        const text = searchable(task);
        if (!words.every(w=>text.includes(w))) continue;
        if (!groups.has(task.family)) groups.set(task.family, []);
        groups.get(task.family).push(task);
        count++;
    }
    $("task-count").textContent = words.length ? `${count} / ${tasks.length}` : tasks.length;
    const tree = $("task-tree");
    const html = [...groups.keys()].sort().map(family=>{
        const members = groups.get(family);
        const links = members.map(t=>`<a class="job${t.id === selected ? " current" : ""}" data-key="${esc(t.id)}"
            href="${esc(taskLink(t.id,params))}"${t.id === selected ? ' aria-current="page"' : ""}>
            ${esc(t.title)}<small>${esc(t.id)}</small></a>`).join("");
        return `<details class="nav-round" data-key="${esc(family)}"${words.length || members.some(t=>t.id === selected) ? " open" : ""}>
            <summary><span class="group-name">${esc(family)}</span><span class="group-count" aria-label="${members.length} tasks">${members.length}</span></summary>
            <div class="group-runs">${links}</div></details>`;
    }).join("");
    paint(tree, html || '<p class="nav-empty">No matching tasks</p>', words.join(" "));
    if (active) {
        tree.querySelector('[aria-current="page"]').closest("details").open = true;
        revealNavSelection(tree);
    }
}

function updateCatalogFilter() {
    const filters = new URLSearchParams({q:$("catalog-query").value, family:$("catalog-family").value, severity:$("catalog-severity").value});
    history.replaceState(null, "", taskLink(null,filters));
    render();
}

function catalogList(tasks, params) {
    const query = params.get("q") || "", family = params.get("family") || "", level = params.get("severity") || "";
    const words = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const matches = tasks.filter(t => {
        const text = [t.id,t.title,t.family,...t.keywords,...t.cwe].join(" ").toLowerCase();
        return (!family || t.family === family) && (!level || t.severity === level) && words.every(w=>text.includes(w));
    });
    const families = [...new Set(tasks.map(t=>t.family))].sort();
    function option(key, label, selected) {
        return `<option value="${esc(key)}"${selected === key ? " selected" : ""}>${esc(label)}</option>`;
    }
    const rows = matches.map(t=>`<tr><th scope="row"><a href="${esc(taskLink(t.id,params))}">${esc(t.title)}</a><small>${esc(t.id)}</small></th>
        <td>${esc(t.family)}</td><td>${esc(severityLevels[t.severity])}</td><td>${esc(t.cwe.join(" · "))}</td><td>${num(t.checks)}</td></tr>`).join("");
    return `<header class="page-heading"><h1>Harbor task catalog</h1><p>${num(tasks.length)} released tasks across ${num(families.length)} families.</p></header>
        <section class="panel catalog-list"><div class="catalog-filters"><label>Search tasks<input id="catalog-query" type="search" value="${esc(query)}" placeholder="ID, name, keyword, or CWE"></label>
        <label>Task family<select id="catalog-family"><option value="">All task families</option>${families.map(f=>option(f,f,family)).join("")}</select></label>
        <label>Severity<select id="catalog-severity"><option value="">All severity levels</option>${Object.entries(severityLevels).map(([k,v])=>option(k,v,level)).join("")}</select></label>
        <small aria-live="polite">${num(matches.length)} / ${num(tasks.length)} tasks</small></div>
        <div class="table-scroll"><table><thead><tr><th>Service / Task ID</th><th>Task family</th><th>Severity</th><th>CWE</th><th>Check</th></tr></thead><tbody>${rows || '<tr><td colspan="5" class="empty">No matching tasks. <a href="#page=tasks">Clear filters</a></td></tr>'}</tbody></table></div></section>`;
}

function catalogDetail(t,params) {
    const format = v => Array.isArray(v) ? v.map(esc).join(" · ") || "—" : esc(v ?? "—");
    const fields = entries => facts(entries.map(([label,value])=>[label,format(value)]));
    const section = (name, content) => `<section class="panel"><div class="panel-head"><h2>${name}</h2></div><div class="catalog-body">${content}</div></section>`;
    const env = t.environment, verifier = t.verifier, venv = verifier.environment, tax = t.taxonomy;
    const packages = scope => Object.entries(t.public_packages[scope] || {}).map(([k,v])=>k+" "+v);
    const runtime = Object.entries(t.runtime).flatMap(([image,profiles])=>Object.entries(profiles).map(([platform,r])=>{
        const roles = Object.entries(t.runtime_images).filter(([,v])=>v===image).map(([k])=>k);
        return [platform+" · "+roles.join(" / "),[r.os?.ID,r.os?.VERSION_ID,r.python?.implementation,r.python?.version,r.openssl].filter(Boolean).join(" · ")];
    }));
    const cvss = [t.cvss.version,t.cvss.status==="not_assessed"?"Not assessed":t.cvss.status,t.cvss.score,t.cvss.vector].filter(v=>v!=null).join(" · ");
    const business = Object.entries(t.business_impact).map(([id,item])=>`<tr><th scope="row"><code>${esc(id)}</code></th><td>${esc(severityLevels[item.level])}</td><td>${esc(item.reason)}</td></tr>`).join("");
    return `<div class="detail-nav"><a class="light-button" href="${esc(taskLink(null,params))}">← Back to task catalog</a></div>
        <header class="page-heading"><h1>${esc(t.title)}</h1><p>${esc(t.name)} · ${esc(t.edition)}</p></header>
        <div class="catalog-detail">${section("Business context and risk",`<p>${esc(t.description)}</p><p>${esc(t.impact)}</p>`+fields([
            ["Task family",t.family],["Task severity",severityLevels[t.severity]],["Severity scheme",t.severity_scheme],["Authors",t.authors],["Keywords",t.keywords],
            ["CWE "+tax.cwe_version,tax.cwe],["OWASP Top 10",tax.owasp_top10],["OWASP API Top 10",tax.owasp_api_top10],["Control references",t.controls],["CVSS",cvss]]))}
        ${section("Service and Harbor environment",fields([["Protocol and business route",(catalogProtocols[t.protocol] || t.protocol)+" · "+t.route],["Harbor Schema",t.schema],
            ["Service environment",`${env.cpus} CPU · ${env.memory_mb} MB · ${env.network_mode}`],["Build timeout",duration(env.build_timeout_sec)],["Agent timeout",duration(t.agent.timeout_sec)],
            ["Verifier environment",`${verifier.environment_mode} · ${venv.cpus} CPU · ${venv.memory_mb} MB · ${venv.network_mode}`],["Verification timeout",duration(verifier.timeout_sec)],
            ["Service image",t.runtime_images.service],["Verifier image",t.runtime_images.verifier],["Release baseline SHA-256",t.digest]]))}
        ${section("Runtime and dependencies",fields([...runtime,...Object.entries(t.middleware_versions).map(([name,versions])=>[name,Object.entries(versions).map(([k,v])=>k+" · "+v)]),
            ["Third-party service packages",packages("service")],["Third-party verifier packages",packages("verifier")],["Service standard library",t.stdlib.service],["Verifier standard library",t.stdlib.verifier]]))}
        ${section("Verification coverage",fields(Object.entries(t.suite_counts).map(([k,n])=>[catalogSuites[k] || k,n+" checks"]))+
            `<h3>Business impact</h3><div class="table-scroll"><table><thead><tr><th>Check</th><th>Impact level</th><th>Business impact rationale</th></tr></thead><tbody>${business}</tbody></table></div>`)}</div>`;
}
