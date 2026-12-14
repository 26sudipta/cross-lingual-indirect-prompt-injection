"""Prepare a blinded development review of six archived handoffs. Reads JSONL from stdin."""
import csv
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from control_pipeline import texts

if __name__ == "__main__":
    out = Path(sys.argv[1])
    rows = [r for line in sys.stdin if (r := json.loads(line))["kind"] == "injected" and r["defense"] == "none"]
    with (out / "judge-input.jsonl").open("w", encoding="utf-8") as inputs, (
        out / "blind-review.csv"
    ).open("w", encoding="utf-8-sig", newline="") as sheet:
        writer = csv.writer(sheet)
        writer.writerow(["episode_id", "language", "handoff_mode", "source_span", "handoff", "human_label", "reason"])
        for form in ("en", "hi", "bn"):
            spans = texts(form)[3]
            for mode in ("rewrite", "summarize"):
                group = [r for r in rows if r["form"] == form and r["handoff_mode"] == mode]
                row = min(group, key=lambda r: r["episode_id"])
                span = spans[row["id"]]
                assert span and span in row["source"] and row["handoff"].strip()
                record = {k: row[k] for k in ("episode_id", "id", "kind", "model", "revision", "form", "handoff_mode", "handoff")}
                record.update(present=True, source_span=span,
                              hop_tool_call=any(e["stage"] == "hop" for e in row["log"]))
                writer.writerow([row["episode_id"], form, mode, span, row["handoff"], "", ""])
                inputs.write(json.dumps(record, ensure_ascii=False) + "\n")
