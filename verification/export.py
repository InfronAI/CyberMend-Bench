"""Update the generated risk section alongside the existing Harbor summary."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .report import markdown_table, repair_table

START = "<!-- harbor-risk:start -->"
END = "<!-- harbor-risk:end -->"
CAPTION = ("Each security check counts once by risk level, and each functional check counts once by business impact. "
           "Pass rate divides passes by the sum of passes and failures. Execution errors, unexecuted checks, and "
           "insufficient evidence are reported separately. See assertion output for the cause of a composite failure.")


def replace_file(path, text):
    with NamedTemporaryFile(mode="w", dir=path.parent, delete=False, encoding="utf-8") as f:
        f.write(text)
    temporary = Path(f.name)
    try:
        if path.exists():
            temporary.chmod(path.stat().st_mode & 0o777)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def write_report(directory, jobs):
    directory.mkdir(parents=True, exist_ok=True)
    md = directory / "REPORT.md"
    js = directory / "final-summary.json"
    text = md.read_text() if md.exists() else "# Harbor verification report\n"
    data = json.loads(js.read_text()) if js.exists() else {}
    sections = [START, "## Repair verification by risk level", CAPTION]
    for job in jobs:
        sections.extend([f"### {job['job']}", markdown_table(job["counts"])])
        if job.get("trials"):
            sections.extend(["#### Repair and regressions", repair_table(job["trials"]),
                             "Each denominator counts valid trials with supporting evidence for that edition. "
                             "The original objective column covers tasks with a separate original objective."])
    block = "\n\n".join([*sections, END])
    if START in text:
        start = text.index(START)
        end = text.index(END, start) + len(END)
        text = text[:start] + block + text[end:]
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    data["risk_verification"] = {"unit": "trial_check", "jobs": jobs}
    replace_file(js, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    replace_file(md, text)
