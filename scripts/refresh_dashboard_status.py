#!/usr/bin/env python3
"""Refresh the static dashboard status from completed GitHub Actions workflows."""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path

import requests


WORKFLOWS = {
    "v13_raw_recovery": ".github/workflows/v13-245-raw-recovery.yml",
    "v13_calendar_validation": ".github/workflows/v13-245-calendar-validation.yml",
    "v13_frozen_replay": ".github/workflows/v13-245-frozen-candidate-replay.yml",
    "v16_48_recovery": ".github/workflows/v16-recover-original-48.yml",
    "v16_161_parity": ".github/workflows/v16-161-calendar-replay.yml",
    "v16_178_replay": ".github/workflows/v16-2024-replay.yml",
}


def main() -> None:
    token = os.environ["GH_TOKEN"]
    repository = os.environ.get("GITHUB_REPOSITORY", "Acexon1212/SILENT-RAPID-")
    root = Path(__file__).resolve().parents[1]
    status_path = root / "dashboard" / "status.json"
    status = json.loads(status_path.read_text(encoding="utf-8"))
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    latest_runs = {}
    api_errors = {}
    for key, workflow_file in WORKFLOWS.items():
        url = f"https://api.github.com/repos/{repository}/actions/workflows/{Path(workflow_file).name}/runs"
        try:
            response = requests.get(url, headers=headers, params={"per_page": 1}, timeout=(5, 20))
            response.raise_for_status()
            runs = response.json().get("workflow_runs", [])
            if not runs:
                continue
            run = runs[0]
            latest_runs[key] = {
                "name": run.get("name"),
                "run_id": run.get("id"),
                "status": run.get("status"),
                "conclusion": run.get("conclusion"),
                "created_at": run.get("created_at"),
                "updated_at": run.get("updated_at"),
                "url": run.get("html_url"),
            }
        except (requests.RequestException, ValueError) as exc:
            api_errors[key] = type(exc).__name__

    status["latest_runs"] = latest_runs
    status["api_errors"] = api_errors
    status["updated_at_utc"] = datetime.now(timezone.utc).isoformat()

    raw = latest_runs.get("v13_raw_recovery")
    if raw:
        if raw["status"] == "in_progress":
            status["pipeline"]["v13_245_raw_recovery"] = f"running — run {raw['run_id']}"
        elif raw["conclusion"] == "success":
            status["pipeline"]["v13_245_raw_recovery"] = f"raw recovery workflow completed; inspect calendar audit — run {raw['run_id']}"
        else:
            status["pipeline"]["v13_245_raw_recovery"] = f"{raw['conclusion'] or raw['status']} — inspect run {raw['run_id']}"

    calendar = latest_runs.get("v13_calendar_validation")
    if calendar and calendar["status"] == "completed":
        status["pipeline"]["v13_245_calendar_validation"] = (
            f"calendar audit workflow {calendar['conclusion']}; inspect manifest — run {calendar['run_id']}"
        )

    frozen = latest_runs.get("v13_frozen_replay")
    if frozen and frozen["status"] == "completed":
        status["pipeline"]["v13_4_engine"] = (
            f"frozen replay workflow {frozen['conclusion']}; inspect artifact for replay/block status — run {frozen['run_id']}"
        )

    recovery = latest_runs.get("v16_48_recovery")
    if recovery:
        if recovery["conclusion"] == "success":
            status["pipeline"]["v16_161_recovery"] = f"48/48 recovered — run {recovery['run_id']}"
        elif recovery["status"] == "completed":
            status["pipeline"]["v16_161_recovery"] = (
                f"recovery incomplete; inspect artifact for current recovered-date count (prior best 27/48) — run {recovery['run_id']}"
            )

    parity = latest_runs.get("v16_161_parity")
    if parity and parity["status"] == "completed":
        status["pipeline"]["v16_161_parity"] = f"parity workflow {parity['conclusion']}; inspect aggregate comparison — run {parity['run_id']}"

    v16 = latest_runs.get("v16_178_replay")
    if v16 and v16["status"] == "completed":
        status["pipeline"]["v16_178_replay"] = f"replay workflow {v16['conclusion']}; inspect result artifact — run {v16['run_id']}"

    if raw and raw.get("url"):
        status["links"]["active_v13_recovery"] = raw["url"]

    status_path.write_text(json.dumps(status, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "updated_at_utc": status["updated_at_utc"],
        "latest_runs": latest_runs,
        "api_errors": api_errors,
    }, indent=2))


if __name__ == "__main__":
    main()
