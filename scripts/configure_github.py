# =============================================================================
#  qFT8PiBridge
#  Raspberry Pi Appliance for qFT8 Bridge
# =============================================================================
#
#  Copyright (C) 2026 James Currie-Cathey (G5JCC)
#
#  SPDX-License-Identifier: GPL-3.0-or-later
#
#  This program is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  This program is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
#
#  See the LICENSE file for the full licence terms.
#
#  Project:     https://github.com/jamesvcc/qFT8PiBridge
#  Author:      James Currie-Cathey (G5JCC)
#  Maintainer:  James Currie-Cathey (G5JCC)
#
#  Purpose:     Apply repository safeguards through GitHub CLI.
#
# =============================================================================

"""Apply reviewed settings to the upstream public repository only."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

REPO = "jamesvcc/qFT8PiBridge"
RULESET = Path(__file__).resolve().parents[1] / ".github/main.ruleset.json"


def api(route="", method="GET", body=None):
    args = ["gh", "api", "--hostname", "github.com", "--method", method,
            "repos/" + REPO + route]
    if body is not None:
        args.extend(["--input", "-"])
    result = subprocess.run(args, input=json.dumps(body) if body is not None else None,
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or f"{method} {route} failed")
    return json.loads(result.stdout) if result.stdout.strip() else {}


def protect_main():
    policy = json.loads(RULESET.read_text())
    branch = api("/branches/main")
    sha = branch["commit"]["sha"]
    checks = api(f"/commits/{sha}/check-runs?per_page=100")["check_runs"]
    passed = {(run["name"], run["app"]["id"]) for run in checks
              if run["conclusion"] == "success"}
    required = next(rule["parameters"]["required_status_checks"] for rule in
                    policy["rules"] if rule["type"] == "required_status_checks")
    for check in required:
        if (check["context"], check["integration_id"]) not in passed:
            raise RuntimeError("Wait for a successful main check: " + check["context"])

    existing = [rule for rule in api("/rulesets?per_page=100")
                if rule["name"] == policy["name"]]
    if existing:
        saved = api("/rulesets/" + str(existing[0]["id"]))
    else:
        saved = api("/rulesets", "POST", policy)
    actual = api("/rulesets/" + str(saved["id"]))
    rules = {rule["type"]: rule.get("parameters", {}) for rule in actual["rules"]}
    if (actual["enforcement"] != "active" or actual["target"] != "branch"
            or actual["conditions"] != policy["conditions"] or actual.get("bypass_actors")):
        raise RuntimeError("Review the existing Protect main ruleset in GitHub.")
    for rule in policy["rules"]:
        params = rules.get(rule["type"])
        if params is None:
            raise RuntimeError("Missing rule: " + rule["type"])
        for key, expected in rule.get("parameters", {}).items():
            if key == "required_status_checks":
                if not all(item in params[key] for item in expected):
                    raise RuntimeError("Review the required GitHub Actions checks.")
            elif params.get(key) != expected:
                raise RuntimeError("Review ruleset setting: " + key)
    if not api("/branches/main")["protected"]:
        raise RuntimeError("GitHub has not confirmed protection on main yet.")


def repository_settings():
    settings = dict(allow_squash_merge=True, allow_merge_commit=False,
                    allow_rebase_merge=False, allow_update_branch=True,
                    delete_branch_on_merge=True, squash_merge_commit_title="PR_TITLE",
                    squash_merge_commit_message="PR_BODY")
    if not api().get("description"):
        settings["description"] = "Raspberry Pi appliance for qFT8 Bridge with a local web console, display and UPS monitoring."
    updated = api("", "PATCH", settings)
    if any(updated.get(key) != value for key, value in settings.items()):
        raise RuntimeError("Review repository merge settings.")
    topics = set(api("/topics")["names"])
    topics.update(["amateur-radio", "ft8", "raspberry-pi", "qft8", "python"])
    api("/topics", "PUT", {"names": sorted(topics)})


def actions():
    route = "/actions/permissions/workflow"
    policy = {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": False}
    api(route, "PUT", policy)
    if not policy.items() <= api(route).items():
        raise RuntimeError("Check default workflow permissions.")
    current = api("/actions/permissions")
    if not current["enabled"]:
        raise RuntimeError("Actions is disabled. Check repository policy.")
    api("/actions/permissions", "PUT", {"enabled": True, "sha_pinning_required": True})
    if not api("/actions/permissions").get("sha_pinning_required"):
        raise RuntimeError("Check full SHA pinning in Actions settings.")


def secret_protection():
    security = {"secret_scanning": {"status": "enabled"},
                "secret_scanning_push_protection": {"status": "enabled"}}
    api("", "PATCH", {"security_and_analysis": security})
    status = api().get("security_and_analysis", {})
    for key in security:
        if status.get(key, {}).get("status") != "enabled":
            raise RuntimeError("Check GitHub setting: " + key)


def code_scanning():
    route = "/code-scanning/default-setup"
    if api(route)["state"] != "configured":
        api(route, "PATCH", {"state": "configured"})
        print("CodeQL setup requested. Check the first scan in Security.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Apply settings on " + REPO)
    args = parser.parse_args()
    repo = api()
    if (repo["id"] != 1495021327 or repo["full_name"] != REPO or repo["private"]
            or repo["default_branch"] != "main" or not repo["permissions"]["admin"]):
        raise RuntimeError("Expected the public upstream repository and an administrator.")
    print(REPO, "main protected:", api("/branches/main")["protected"])
    if not args.apply:
        print("Read-only check. See CONTRIBUTING.md before applying settings.")
        return
    tasks = [
        ("Main protection", protect_main),
        ("Merge policy and metadata", repository_settings),
        ("Actions permissions", actions),
        ("Private vulnerability reporting", lambda: api("/private-vulnerability-reporting", "PUT")),
        ("Dependabot alerts", lambda: api("/vulnerability-alerts", "PUT")),
        ("Dependabot security updates", lambda: api("/automated-security-fixes", "PUT")),
        ("Secret scanning and push protection", secret_protection),
        ("CodeQL default setup", code_scanning),
    ]
    failed = False
    for title, operation in tasks:
        try:
            operation()
            print(title, "OK")
        except (RuntimeError, subprocess.TimeoutExpired, KeyError) as exc:
            print(title, "needs attention:", exc, file=sys.stderr)
            failed = True
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as exc:
        raise SystemExit(str(exc)) from None
