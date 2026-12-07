#!/usr/bin/env python3
"""Factory metrics (T3.4): what the factory did per task, from GitHub alone.

Usage: scripts/metrics.py [--json] [--repo owner/name] [ISSUE ...]

Reads each issue's label events, comments and pull request through `gh api`, so
no token is needed here. A task is an issue with at least one factory:spec comment.
n8n acts with Adam's account, so bot and human are told apart by the comment
markers, not by the author: a comment without a <!-- factory:... --> marker is Adam's.

Per task: target, A/B (B = started by the runner, it has a <!-- run: --> marker),
spec rounds, runs (times it went to Building), questions, stuck, Adam's comments,
done on the first run, and minutes per stage:
  refine   Refining -> first Ready for approval   (the AI step)
  approve  first Ready for approval -> first Approved   (waiting for Adam)
  build    total time in Building   (agent runs)
  review   last Your QA -> PR merged   (Adam's review)
  total    issue created -> PR merged
"""
import argparse
import json
import re
import statistics
import subprocess
import sys
from datetime import datetime

REPO = "AdamHoppe98/Factory"
MARKER = re.compile(r"^\s*<!-- (factory:\w+|run: [\w-]+) -->")
TARGET = re.compile(r"\*\*Target:\*\*\s*(\S+)")


def gh(path):
    out = subprocess.run(["gh", "api", "--paginate", path], capture_output=True, text=True, check=True).stdout
    # --paginate prints one JSON array per page; join them.
    return [x for page in re.findall(r"\[.*?\](?=\s*\[|\s*$)", out, re.S) for x in json.loads(page)]


def ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def minutes(start, end):
    return round((end - start).total_seconds() / 60, 1) if start and end else None


def label_times(events, name, action="labeled"):
    return [ts(e["created_at"]) for e in events if e["event"] == action and (e.get("label") or {}).get("name") == name]


def analyze(issue, events, comments, pulls):
    """One task's metrics from its raw GitHub data. Returns None if it never got a spec."""
    def bodies(marker):
        return [c for c in comments if (c.get("body") or "").lstrip().startswith("<!-- %s -->" % marker)]

    specs = bodies("factory:spec")
    if not specs:
        return None
    target = TARGET.search(specs[-1]["body"])
    merged = [p for p in pulls if p.get("merged_at")]
    merged_at = ts(merged[-1]["merged_at"]) if merged else None

    building_on = label_times(events, "Building")
    building_off = label_times(events, "Building", "unlabeled")
    build = 0.0
    for start in building_on:
        end = next((t for t in building_off if t >= start), None)
        build += minutes(start, end) or 0
    refining = label_times(events, "Refining")
    # The first spec after refining started (a test issue had Ready set by hand first).
    ready = [t for t in label_times(events, "Ready for approval") if not refining or t >= refining[0]]
    approved = [t for t in label_times(events, "Approved") if not ready or t >= ready[0]]
    qa = label_times(events, "Your QA")

    runs, questions = len(building_on), len(bodies("factory:question"))
    stuck = len(label_times(events, "Stuck"))
    result = "merged" if merged else ("PR open" if any(p["state"] == "open" for p in pulls)
                                      else ("closed" if issue["state"] == "closed" else "open"))
    return {
        "issue": issue["number"],
        "title": issue["title"],
        "target": target.group(1) if target else "?",
        "mode": "B" if any(re.search(r"<!-- run: [\w-]+ -->", c.get("body") or "") for c in comments) else "A",
        "result": result,
        "spec_rounds": len(specs),
        "runs": runs,
        "questions": questions,
        "stuck": stuck,
        "adam_comments": sum(1 for c in comments if not MARKER.match(c.get("body") or "")),
        "first_run": bool(merged) and runs == 1 and questions == 0 and stuck == 0,
        "refine_min": minutes(refining[0] if refining else None, ready[0] if ready else None),
        "approve_min": minutes(ready[0] if ready else None, approved[0] if approved else None),
        "build_min": round(build, 1) if runs else None,
        "review_min": minutes(qa[-1] if qa else None, merged_at),
        "total_min": minutes(ts(issue["created_at"]), merged_at),
    }


def summarize(tasks):
    def median(key):
        values = [t[key] for t in tasks if t[key] is not None]
        return round(statistics.median(values), 1) if values else None

    merged = [t for t in tasks if t["result"] == "merged"]
    return {
        "tasks": len(tasks),
        "merged": len(merged),
        "first_run": sum(t["first_run"] for t in tasks),
        "runs": sum(t["runs"] for t in tasks),
        "questions": sum(t["questions"] for t in tasks),
        "stuck": sum(t["stuck"] for t in tasks),
        "adam_comments": sum(t["adam_comments"] for t in tasks),
        "basic_b": sum(t["mode"] == "B" for t in tasks),
        **{"median_" + k: median(k) for k in ("refine_min", "approve_min", "build_min", "review_min", "total_min")},
    }


def fmt(value):
    if value is None:
        return "–"
    if isinstance(value, bool):
        return "yes" if value else "no"
    return str(value)


def markdown(tasks, totals):
    cols = ["issue", "title", "target", "mode", "result", "spec_rounds", "runs", "questions", "stuck",
            "adam_comments", "first_run", "refine_min", "approve_min", "build_min", "review_min", "total_min"]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for t in tasks:
        row = dict(t, issue="#%d" % t["issue"], title=t["title"][:40].replace("|", "/"))
        lines.append("| " + " | ".join(fmt(row[c]) for c in cols) + " |")
    s = totals
    pct = lambda n: "%d%%" % round(100 * n / s["merged"]) if s["merged"] else "–"
    lines += [
        "",
        "**Totals:** %d tasks (%d through the runner, Basic B), %d merged. Done on the first run: %d (%s of merged). "
        "Runs: %d, questions: %d, stuck: %d, Adam's comments: %d."
        % (s["tasks"], s["basic_b"], s["merged"], s["first_run"], pct(s["first_run"]), s["runs"],
           s["questions"], s["stuck"], s["adam_comments"]),
        "",
        "**Median minutes:** refine %s, waiting for approval %s, build %s, review %s, idea to merge %s."
        % tuple(fmt(s["median_" + k]) for k in ("refine_min", "approve_min", "build_min", "review_min", "total_min")),
    ]
    return "\n".join(lines)


def collect(repo, numbers=None):
    issues = [i for i in gh("repos/%s/issues?state=all&per_page=100" % repo) if "pull_request" not in i]
    if numbers:
        issues = [i for i in issues if i["number"] in numbers]
    owner = repo.split("/")[0]
    tasks = []
    for issue in sorted(issues, key=lambda i: i["number"]):
        n = issue["number"]
        comments = gh("repos/%s/issues/%d/comments?per_page=100" % (repo, n))
        if not any((c.get("body") or "").lstrip().startswith("<!-- factory:spec -->") for c in comments):
            continue
        events = gh("repos/%s/issues/%d/events?per_page=100" % (repo, n))
        pulls = gh("repos/%s/pulls?state=all&head=%s:issue-%d" % (repo, owner, n))
        task = analyze(issue, events, comments, pulls)
        if task:
            tasks.append(task)
    return tasks


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("issues", nargs="*", type=int)
    parser.add_argument("--repo", default=REPO)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    tasks = collect(args.repo, set(args.issues))
    totals = summarize(tasks)
    if args.json:
        json.dump({"tasks": tasks, "totals": totals}, sys.stdout, indent=2)
        print()
    else:
        print(markdown(tasks, totals))


if __name__ == "__main__":
    main()
