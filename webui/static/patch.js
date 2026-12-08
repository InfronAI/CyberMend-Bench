let diffLayout = "unified";
const diffStatus = {added:"Added",deleted:"Deleted",modified:"Modified"};
function diffNumbers(file) {
    return file.added == null ? "" : `<span class="diff-count"><b>+${num(file.added)}</b> <b>−${num(file.deleted)}</b></span>`;
}
function diffText(row) {
    return `<span class="diff-sign" aria-hidden="true">${esc(row[0])}</span>${esc(row[3])}${row[4] ? '<small class="no-eol">No newline at end of file</small>' : ""}`;
}
function joinedRow(row) {
    const style = row[0] === "+" ? "insert" : row[0] === "-" ? "remove" : "";
    return `<tr class="${style}"><td class="gutter">${row[1] ?? ""}</td><td class="gutter">${row[2] ?? ""}</td><td class="diff-code">${diffText(row)}</td></tr>`;
}
function splitSide(row, index) {
    if (!row) return '<td class="gutter gap"></td><td class="diff-code gap"></td>';
    const style = row[0] === "+" ? "insert" : row[0] === "-" ? "remove" : "";
    return `<td class="gutter ${style}">${row[index] ?? ""}</td><td class="diff-code ${style}">${diffText(row)}</td>`;
}
function splitLines(lines) {
    let html = "", i = 0;
    while (i < lines.length) {
        if (lines[i][0] === " ") {
            html += `<tr>${splitSide(lines[i],1)}${splitSide(lines[i],2)}</tr>`;
            i++;
            continue;
        }
        const minus = [], plus = [];
        while (i < lines.length && lines[i][0] !== " ") {
            (lines[i][0] === "-" ? minus : plus).push(lines[i++]);
        }
        for (let k = 0; k < Math.max(minus.length,plus.length); k++) {
            html += `<tr>${splitSide(minus[k],1)}${splitSide(plus[k],2)}</tr>`;
        }
    }
    return html;
}
function fileDiff(file) {
    const split = diffLayout === "split";
    const groups = file.hunks.map(h =>
        `<tr class="hunk"><td colspan="${split ? 4 : 3}">${esc(h.header)}</td></tr>` +
        (split ? splitLines(h.lines) : h.lines.map(joinedRow).join(""))).join("");
    const heading = split ? '<thead><tr><th colspan="2">Before</th><th colspan="2">After</th></tr></thead>' : "";
    const table = groups ? `<div class="diff-scroll"><table class="diff-table ${split ? "split" : ""}" aria-label="${esc(file.name)} code diff">${heading}<tbody>${groups}</tbody></table></div>` : "";
    return `<details class="diff-file" data-key="${esc(file.name)}" open><summary><code>${esc(file.name)}</code><span>${diffStatus[file.status]}</span>${diffNumbers(file)}</summary>
        ${file.note ? `<p class="diff-note">${esc(file.note)}</p>` : ""}${table}
        ${file.truncated ? '<p class="diff-note">The preview reached its line limit.</p>' : ""}
        ${!table && !file.note && !file.truncated ? '<p class="diff-note">Empty file</p>' : ""}</details>`;
}
function patchView(t) {
    const data = t.patch;
    if (!data) return '<p class="hint" role="status">Loading submission changes…</p>';
    if (data.source === "unavailable") return `<p class="hint">${esc(data.notice || "This trial has no workspace snapshots or successful write records.")}</p>`;
    const hint = data.source === "snapshot" ? "Workspace before execution → workspace before verification · /app" :
        "Reconstructed from successful Write and Edit operations in /app. Shell edits and changes from other tools may be missing.";
    if (!data.files.length) return `<p class="hint">${hint}</p><p class="diff-note">No file changes found in the available records.</p>`;
    const total = data.files.reduce((sum,f) => ({added:sum.added+(f.added||0),deleted:sum.deleted+(f.deleted||0)}),{added:0,deleted:0});
    return `<div class="diff-head"><strong>${num(data.files.length)} changed files</strong>${diffNumbers(total)}
        <div class="diff-switch" role="group" aria-label="Diff layout">${[["unified","Unified"],["split","Side by side"]].map(([key,label]) =>
            `<button data-layout="${key}" aria-pressed="${key === diffLayout}">${label}</button>`).join("")}</div></div>
        <p class="diff-source">${hint}</p>${data.files.map(fileDiff).join("")}`;
}
