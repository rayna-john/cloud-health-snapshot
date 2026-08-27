# Cloud Health Snapshot

A lightweight tool that models the kind of architecture health review a
Technical Account Manager runs for a customer's GCP environment. Takes a
JSON export of project metadata and produces a one-page HTML report
flagging:

- **Idle / underutilized compute** — terminated instances still incurring
  cost, or low-CPU instances unused for 14+ days
- **IAM over-permissioning** — broad project-level roles (Owner/Editor)
  that could be scoped down
- **Budget alert coverage gaps** — billing scopes with no budget, or
  budgets missing a 100% threshold alert
- **Overall health score** (0–100)

## Usage

```bash
python health_check.py sample_gcp_project.json > report.html
```

Open `report.html` in a browser.

## Why this exists

Built as a small proof of concept for the kind of platform-health,
architectural-stability checks a TAM does manually during customer
reviews — automated into something a team could adapt for actual
GCP resource exports (Cloud Asset Inventory, IAM Policy Analyzer, and
Billing Budgets API outputs map cleanly onto this same schema).

## Stack

Pure Python standard library (`json`, `sys`, `datetime`) — no
dependencies to install. Single-file dashboard output, no build step.
