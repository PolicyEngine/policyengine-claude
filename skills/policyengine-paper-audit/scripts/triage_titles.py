"""Fast title-level triage of a paper list before the full-text decision prompt.

Input: a JSON export from the Policy Replication site ({"results": [...]}) or a JSON list
of objects with `paper_id`, `title` and (optional) `venue`.
Output: one line per KEEP or MAYBE paper, and the full labels in <input>.triage.json.

Each batch of titles is sent to the Claude Code CLI in print mode with no tools, so the
model sees only the filled prompt (references/triage_prompt.md).

Usage:
    python triage_titles.py papers.json [--model sonnet] [--batch 150] [--workers 5]
"""

import argparse
import concurrent.futures as cf
import json
import subprocess
from pathlib import Path

PROMPT = (Path(__file__).resolve().parent.parent / "references" / "triage_prompt.md").read_text()


def load(path: Path) -> list[dict]:
    data = json.loads(path.read_text())
    return data["results"] if isinstance(data, dict) else data


def parse(text: str) -> list[dict]:
    out = []
    for line in text.splitlines():
        line = line.strip().rstrip(",")
        if line.startswith("{"):
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def run_batch(batch: list[dict], model: str) -> list[dict]:
    lines = "\n".join(f"{p['paper_id']} | {p['title']} | {p.get('venue') or ''}" for p in batch)
    proc = subprocess.run(
        ["claude", "-p", "--model", model, "--tools", "", "--no-session-persistence",
         "--setting-sources", "", "--strict-mcp-config"],
        input=PROMPT.replace("{{PAPERS}}", lines), capture_output=True, text=True, timeout=900,
    )
    return parse(proc.stdout)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("papers", type=Path)
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--batch", type=int, default=150)
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    papers = load(a.papers)
    batches = [papers[i:i + a.batch] for i in range(0, len(papers), a.batch)]
    with cf.ThreadPoolExecutor(a.workers) as ex:
        labels = [x for res in ex.map(lambda b: run_batch(b, a.model), batches) for x in res]
    a.papers.with_suffix(".triage.json").write_text(json.dumps(labels, indent=1))
    by_id = {str(p["paper_id"]): p for p in papers}
    seen = {str(x.get("id")) for x in labels}
    missing = [pid for pid in by_id if pid not in seen]
    print(f"labeled {len(labels)} of {len(papers)}; missing {len(missing)}")
    for label in ("KEEP", "MAYBE"):
        rows = [x for x in labels if x.get("label") == label]
        print(f"\n{label} ({len(rows)})")
        for x in rows:
            p = by_id.get(str(x.get("id")), {})
            print(f"  {x.get('id')}\t{p.get('title', '?')[:100]} -- {x.get('why', '')}")
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
