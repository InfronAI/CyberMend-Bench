"use strict";

const rankMetrics = {overall:"Overall pass rate", security:"Security repair pass rate", business:"Business functionality pass rate"};

function collectLeaderboard(jobs, round) {
    const entries = new Map();
    const tasks = new Set();
    let runs = 0, unassigned = 0;
    for (const job of jobs) {
        if (archivedTrial(job)) continue;
        const paths = navPaths(job);
        const [jobRound, agent, model] = paths[0];
        if (round && jobRound !== round) continue;
        if (paths.length !== 1) { unassigned++; continue; }
        runs++;
        const key = JSON.stringify([agent, model]);
        if (!entries.has(key)) entries.set(key, {agent, model, tasks:new Map(), sources:new Map()});
        const entry = entries.get(key);
        for (const trial of job.trials) {
            tasks.add(trial.task);
            if (trial.status !== "pass" && trial.status !== "fail") continue;
            const time = Date.parse(trial.finished_at || trial.started_at || job.started_at) || 0;
            const id = JSON.stringify([job.id, trial.id]);
            const prev = entry.tasks.get(trial.task);
            if (!prev || time > prev.time || (time === prev.time && id > prev.id)) {
                entry.tasks.set(trial.task, {trial, job, id, time});
            }
        }
    }
    for (const entry of entries.values()) {
        entry.metrics = Object.fromEntries(Object.keys(rankMetrics).map(k => [k, {pass:0, fail:0}]));
        for (const {trial, job} of entry.tasks.values()) {
            entry.sources.set(job.id, job);
            for (const metric of Object.keys(rankMetrics)) {
                const outcome = metric === "overall" ? trial.status : trial.strict_verdicts?.[metric];
                if (outcome === "pass" || outcome === "fail") entry.metrics[metric][outcome]++;
            }
        }
    }
    return {entries:[...entries.values()].filter(entry => entry.tasks.size > 0), taskCount:tasks.size, runs, unassigned};
}

function compareMetric(a, b, metric) {
    const x = a.metrics[metric], y = b.metrics[metric];
    const nx = x.pass + x.fail, ny = y.pass + y.fail;
    if (!nx || !ny) return Number(Boolean(ny)) - Number(Boolean(nx));
    return y.pass * nx - x.pass * ny;
}

function leaderboardPage(jobs, params) {
    const round = params.get("round") || "";
    const metric = Object.hasOwn(rankMetrics, params.get("metric")) ? params.get("metric") : "overall";
    const rounds = [...new Set(jobs.filter(j=>!archivedTrial(j)).map(j=>navPaths(j)[0][0]))].sort().reverse();
    const board = collectLeaderboard(jobs, round);
    const baseline = e => ["nop", "oracle"].includes(e.agent);
    function standings(entries, reference) {
        entries.sort((a,b)=>compareMetric(a,b,metric) || a.agent.localeCompare(b.agent) || a.model.localeCompare(b.model));
        let rank = 0;
        const rows = entries.map((entry,i)=>{
            if (!i || compareMetric(entries[i-1],entry,metric)) rank=i+1;
            const scored = entry.metrics[metric].pass + entry.metrics[metric].fail;
            const sources = [...entry.sources.values()].map(j=>`<a href="${esc(href(j.id))}">${esc(navPaths(j)[0][0])} · ${esc(j.name)}</a>`).join("");
            const scores = Object.entries(entry.metrics).map(([key,counts])=>{
                const {rate,decided} = checkRate(counts);
                return `<td class="${key === metric ? "rank-selected" : ""}"><strong>${rate}</strong><small>${num(counts.pass)} / ${num(decided)}</small></td>`;
            }).join("");
            return `<tr data-key="${esc(JSON.stringify([entry.agent,entry.model]))}">
                ${reference ? "" : `<td class="place">${scored ? rank : "—"}</td>`}
                <th scope="row"><span>${esc(entry.agent)}</span><small>${esc(entry.model)}</small></th>
                ${scores}<td>${num(entry.tasks.size)} / ${num(board.taskCount)}</td>
                <td>${sources ? `<details class="rank-sources"><summary>${entry.sources.size} runs</summary>${sources}</details>` : "—"}</td></tr>`;
        }).join("");
        return `<section class="panel"><div class="panel-head"><h2>${reference ? "Baselines" : "Model rankings"}</h2><small>${reference ? "Reference runs" : "Ranked by " + rankMetrics[metric].toLowerCase()}</small></div>
            <div class="table-scroll" tabindex="0" role="region" aria-label="${reference ? "Baselines" : "Model rankings"}"><table class="rank-table"><thead><tr>${reference ? "" : "<th>Rank</th>"}<th>Agent / Model</th>
            ${Object.values(rankMetrics).map(label=>`<th>${label}</th>`).join("")}<th>Scored / In scope</th><th>Source runs</th></tr></thead>
            <tbody>${rows || '<tr><td colspan="7" class="empty">No models have been evaluated in this round.</td></tr>'}</tbody></table></div></section>`;
    }
    const models = board.entries.filter(e=>!baseline(e)), refs = board.entries.filter(baseline);
    const options = rounds.includes(round) || !round ? rounds : [round,...rounds];
    return `<header class="page-heading"><h1>Leaderboard</h1><p>Compare agent and model pass rates under the strict verification criteria.</p></header>
        <div class="board-filters"><label>Experiment round<select id="rank-round"><option value="">All rounds</option>${options.map(r=>`<option value="${esc(r)}" ${round===r?"selected":""}>${esc(r)}</option>`).join("")}</select></label>
        <label>Rank by<select id="rank-metric">${Object.entries(rankMetrics).map(([key,label])=>`<option value="${key}" ${metric===key?"selected":""}>${label}</option>`).join("")}</select></label>
        <span class="muted">${num(models.length)} evaluated combinations · ${num(board.runs)} runs</span></div>
        ${standings(models,false)}${refs.length ? standings(refs,true) : ""}
        <p class="ranking-note">Uses the latest valid score per agent, model, and task in the selected rounds. Each percentage shows passes over determinate scores. An em dash indicates a zero denominator. Equal rates share a rank. Coverage includes tasks present in the selected runs, which may span task editions.${board.unassigned ? ` ${board.unassigned} runs with multiple agents could not be assigned to one combination.` : ""}</p>`;
}
