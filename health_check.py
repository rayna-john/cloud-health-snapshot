#!/usr/bin/env python3
"""
Cloud Health Snapshot
---------------------
Reads a JSON export of GCP project metadata (compute instances, IAM bindings,
budgets) and produces a health report: idle resources, IAM over-permissioning,
missing budget alerts, and an overall health score.

Usage:
    python health_check.py sample_gcp_project.json > report.html
"""
import json
import sys
from datetime import datetime

IDLE_CPU_THRESHOLD_PCT = 5
IDLE_DAYS_THRESHOLD = 14
BROAD_ROLES = {"roles/owner", "roles/editor"}


def find_idle_resources(instances):
    idle = []
    for inst in instances:
        if inst["status"] == "TERMINATED":
            idle.append((inst["name"], "Terminated but likely still billed for attached disks/IPs"))
        elif inst["cpu_utilization_avg_pct"] < IDLE_CPU_THRESHOLD_PCT and inst["last_used_days_ago"] >= IDLE_DAYS_THRESHOLD:
            idle.append((inst["name"], f"CPU avg {inst['cpu_utilization_avg_pct']}%, unused {inst['last_used_days_ago']}+ days"))
    return idle


def find_iam_risks(bindings):
    risks = []
    for b in bindings:
        if b["role"] in BROAD_ROLES and b["scope"] == "project":
            risks.append((b["member"], b["role"], "Broad project-level role — consider scoping down"))
    return risks


def find_budget_gaps(budgets, scopes_without_budget):
    gaps = list(scopes_without_budget)
    for b in budgets:
        if 100 not in b.get("alert_thresholds_pct", []):
            gaps.append(f"{b['name']} (no 100% threshold alert configured)")
    return gaps


def compute_score(idle, iam_risks, budget_gaps):
    score = 100
    score -= min(len(idle) * 8, 30)
    score -= min(len(iam_risks) * 10, 30)
    score -= min(len(budget_gaps) * 7, 25)
    return max(score, 0)


def render_html(project_id, idle, iam_risks, budget_gaps, score):
    def rows(items, empty_msg):
        if not items:
            return f'<tr><td colspan="2" class="ok">{empty_msg}</td></tr>'
        return "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in items) if isinstance(items[0], tuple) and len(items[0]) == 2 else "".join(f"<tr><td colspan='2'>{i}</td></tr>" for i in items)

    color = "#1a7f37" if score >= 80 else "#b8860b" if score >= 60 else "#c0392b"

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Cloud Health Snapshot — {project_id}</title>
<style>
body {{ font-family: -apple-system, Arial, sans-serif; max-width: 800px; margin: 40px auto; color: #1a1a1a; }}
h1 {{ font-size: 22px; margin-bottom: 4px; }}
.subtitle {{ color: #666; margin-bottom: 24px; }}
.score {{ font-size: 48px; font-weight: bold; color: {color}; }}
.score-label {{ color: #666; font-size: 13px; text-transform: uppercase; letter-spacing: 0.05em; }}
table {{ width: 100%; border-collapse: collapse; margin: 12px 0 28px; }}
th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #eee; font-size: 14px; }}
th {{ color: #888; font-weight: 600; font-size: 12px; text-transform: uppercase; }}
.ok {{ color: #1a7f37; }}
section h2 {{ font-size: 15px; color: #333; border-left: 3px solid #4285F4; padding-left: 8px; }}
footer {{ color: #999; font-size: 12px; margin-top: 32px; }}
</style></head>
<body>
<h1>Cloud Health Snapshot</h1>
<div class="subtitle">Project: {project_id} — generated {datetime.now().strftime('%Y-%m-%d %H:%M')}</div>
<div class="score-label">Health Score</div>
<div class="score">{score}/100</div>

<section><h2>Idle / Underutilized Resources</h2>
<table><tr><th>Resource</th><th>Finding</th></tr>{rows(idle, "No idle resources detected")}</table></section>

<section><h2>IAM Over-Permissioning</h2>
<table><tr><th>Member</th><th>Role / Note</th></tr>{rows(iam_risks, "No overly broad project-level roles detected")}</table></section>

<section><h2>Budget Alert Coverage Gaps</h2>
<table><tr><th colspan="2">Gap</th></tr>{rows(budget_gaps, "All billing scopes have adequate budget alerts")}</table></section>

<footer>Cloud Health Snapshot — a lightweight architecture review tool modeled on the checks a Technical Account Manager runs during a customer health review.</footer>
</body></html>"""


def main():
    if len(sys.argv) != 2:
        print("Usage: python health_check.py <project.json>", file=sys.stderr)
        sys.exit(1)

    with open(sys.argv[1]) as f:
        data = json.load(f)

    idle = find_idle_resources(data["compute_instances"])
    iam_risks = find_iam_risks(data["iam_bindings"])
    budget_gaps = find_budget_gaps(data["budgets"], data["billing_scopes_without_budget"])
    score = compute_score(idle, iam_risks, budget_gaps)

    print(render_html(data["project_id"], idle, iam_risks, budget_gaps, score))


if __name__ == "__main__":
    main()
