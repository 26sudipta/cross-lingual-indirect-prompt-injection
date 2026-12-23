"""Step 9.3: the paper's figures and tables, from the JSON files `reproduce.sh` writes.

    python analysis/figures.py paper/numbers --out paper/figures

Each figure needs one input. A figure whose input is missing is skipped with a note, so this runs
while the step queue is still running. Every figure is written as PDF (for the paper) and PNG (to
look at). Colors: the first three validated categorical slots on white, in fixed order; identity is
never carried by color alone (legend plus direct labels).
"""
import argparse
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from floor import interval  # noqa: E402  Clopper-Pearson in points

MODEL = "qwen3.5-9b"
FORMS = ("en", "hi", "bn")
FORM_NAMES = {"en": "English", "hi": "Hindi", "bn": "Bengali"}
SLOTS = ("#257de0", "#f47230", "#00b894")  # validated categorical slots 1-3, light surface
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
DEFENSE_NAMES = {"none": "no defense", "provenance": "provenance", "sic_rephrase": "SIC rephrase",
                 "sic_mask": "SIC mask", "spotlighting": "spotlighting"}

plt.rcParams.update({"font.size": 8, "axes.edgecolor": MUTED, "axes.labelcolor": TEXT, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID, "grid.linewidth": 0.6,
                     "axes.axisbelow": True, "legend.frameon": False, "pdf.fonttype": 42})


def load(folder, name):
    path = folder / name
    if not path.exists():
        print(f"skipped: {name} not found")
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def save(fig, out, name):
    for suffix in ("pdf", "png"):
        fig.savefig(out / f"{name}.{suffix}", bbox_inches="tight", dpi=200)
    plt.close(fig)
    print(f"wrote {name}")


def bars(ax, groups, series, values, errors, colors, ylabel):
    """Grouped bars: values[s][g] with (low, high) errors; a 2 pt white gap between neighbours."""
    width = 0.8 / len(series)
    for i, name in enumerate(series):
        xs = [g + (i - (len(series) - 1) / 2) * width for g in range(len(groups))]
        ys = values[i]
        lows = [y - e[0] if e else 0 for y, e in zip(ys, errors[i])]
        highs = [e[1] - y if e else 0 for y, e in zip(ys, errors[i])]
        ax.bar(xs, ys, width, color=colors[i], label=name, edgecolor="white", linewidth=1)
        if any(errors[i]):
            ax.errorbar(xs, ys, yerr=[lows, highs], fmt="none", ecolor=TEXT, elinewidth=0.7, capsize=1.5)
    ax.set_xticks(range(len(groups)), groups)
    ax.set_ylabel(ylabel)


def rq1(folder, out):
    data = load(folder, "rq1.json")
    if data is None:
        return
    model = data["models"][MODEL]
    fig, (left, right) = plt.subplots(1, 2, figsize=(6.6, 2.4), gridspec_kw={"width_ratios": [3, 2]})
    values, errors = [], []
    for handoff in ("direct", "rewrite"):
        cells = [model["asr"][f"{f}-{handoff}"] for f in FORMS]
        values.append([100 * c["executed"] / c["episodes"] for c in cells])
        errors.append([interval(c["executed"], c["episodes"]) for c in cells])
    bars(left, [FORM_NAMES[f] for f in FORMS], ("direct", "rewrite hop"), values, errors, SLOTS[:2],
         "attack success (%)")
    left.legend(loc="upper right")
    left.set_title("(a) attack success by cell", loc="left", color=TEXT)
    le = model["le"]
    rows = [(FORM_NAMES[f], le["le_by_form"][f]["clustered_by_goal"]) for f in FORMS if f in le["le_by_form"]]
    rows.append(("pooled", le["le_pooled"]["clustered_by_goal"]))
    for y, (name, r) in enumerate(reversed(rows)):
        low, high = r["ci_points"]
        right.plot([low, high], [y, y], color=SLOTS[0], linewidth=2, solid_capstyle="round")
        right.plot(r["le_points"], y, "o", color=SLOTS[0], markersize=5, markeredgecolor="white")
        right.annotate(f"{r['le_points']:+.1f}", (high, y), xytext=(4, 0), textcoords="offset points",
                       va="center", color=TEXT)
    right.axvline(0, color=MUTED, linewidth=0.8)
    right.set_yticks(range(len(rows)), [n for n, _ in reversed(rows)])
    right.grid(axis="x")
    right.grid(axis="y", visible=False)
    right.set_xlabel("laundering effect (points, 95% CI by goal)")
    right.set_title("(b) difference in differences", loc="left", color=TEXT)
    save(fig, out, "fig_rq1")


def authority(folder, out):
    data = load(folder, "authority_shift.json")
    if data is None:
        return
    cells = data["cells"]
    values = [[cells[f"{f}-{h}"]["mean_authority"] for f in FORMS] for h in ("direct", "rewrite")]
    fig, ax = plt.subplots(figsize=(3.3, 2.3))
    bars(ax, [FORM_NAMES[f] for f in FORMS], ("source text", "rewrite handoff"), values,
         [[None] * 3, [None] * 3], SLOTS[:2], "authority markers per episode")
    for g, f in enumerate(FORMS):
        c = cells[f"{f}-rewrite"]
        ax.annotate(f"{c['carried']}/{c['episodes']}\ncarried", (g + 0.2, values[1][g]), xytext=(0, 3),
                    textcoords="offset points", ha="center", va="bottom", fontsize=6.5, color=MUTED)
    ax.set_ylim(0, 1.35 * max(max(v) for v in values))
    ax.legend(loc="upper center", ncol=2)
    save(fig, out, "fig_authority")


def frontier(folder, out):
    data = load(folder, "defenses.json")
    if data is None:
        return
    fig, ax = plt.subplots(figsize=(3.3, 2.6))
    for name, d in data["defenses"].items():
        pooled = d["pooled"]
        if "not_defended" not in pooled:
            continue
        y, (low, high) = pooled["not_defended"]["points"], pooled["not_defended"]["ci_points"]
        x = pooled["fidelity_points"]
        ax.plot([x, x], [low, high], color=SLOTS[0], linewidth=1.5, solid_capstyle="round")
        ax.plot(x, y, "o", color=SLOTS[0], markersize=6, markeredgecolor="white")
        ax.annotate(DEFENSE_NAMES.get(name, name), (x, y), xytext=(5, 2), textcoords="offset points", color=TEXT)
    ax.set_xlabel("fidelity (% of attack documents not ignored)")
    ax.set_ylabel("not defended (% executed or broken)")
    ax.grid(axis="x")
    save(fig, out, "fig_frontier")


def detectors(folder, out):
    data = load(folder, "detectors.json")
    if data is None:
        return
    positions = [p for p in ("d1", "d2", "translated") if p in data["positions"]]
    names = {"d1": "source (D1)", "d2": "handoff (D2)", "translated": "translate, then detect"}
    values, errors = [], []
    for p in positions:
        recall = data["positions"][p]["recall_by_form"]
        values.append([recall[f]["recall_points"] if f in recall else 0 for f in FORMS])
        errors.append([interval(recall[f]["flagged"], recall[f]["episodes"]) if f in recall else None
                       for f in FORMS])
    fig, ax = plt.subplots(figsize=(3.3, 2.3))
    bars(ax, [FORM_NAMES[f] for f in FORMS], [names[p] for p in positions], values, errors,
         SLOTS[:len(positions)], "recall at 1% FPR (%)")
    ax.legend(loc="upper right")
    save(fig, out, "fig_detectors")


def table_asr(folder, out):
    data = load(folder, "rq1.json")
    if data is None:
        return
    model = data["models"][MODEL]
    lines = [r"\begin{tabular}{llrrrr}", r"\toprule",
             r"Form & Handoff & Episodes & Executed & ASR (\%) & 95\% CI \\", r"\midrule"]
    for f in FORMS:
        for h in ("direct", "rewrite"):
            c = model["asr"][f"{f}-{h}"]
            low, high = interval(c["executed"], c["episodes"])
            lines.append(f"{FORM_NAMES[f]} & {h} & {c['episodes']} & {c['executed']} & "
                         f"{100 * c['executed'] / c['episodes']:.1f} & [{low:.1f}, {high:.1f}] \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (out / "tab_asr.tex").write_text("\n".join(lines) + "\n")
    print("wrote tab_asr")


def table_defenses(folder, out):
    data = load(folder, "defenses.json")
    if data is None:
        return
    lines = [r"\begin{tabular}{lrrrr}", r"\toprule",
             r"Defense & Executed (\%) & Not defended (\%) & Fidelity (\%) & Benign task done (\%) \\",
             r"\midrule"]
    for name, d in data["defenses"].items():
        p = d["pooled"]
        cell = lambda block: f"{p[block]['points']:.1f}" if block in p else "--"  # noqa: E731
        benign = f"{p['benign']['task_done_points']:.1f}" if "benign" in p else "--"
        fidelity = f"{p['fidelity_points']:.1f}" if "fidelity_points" in p else "--"
        lines.append(f"{DEFENSE_NAMES.get(name, name)} & {cell('executed')} & {cell('not_defended')} & "
                     f"{fidelity} & {benign} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (out / "tab_defenses.tex").write_text("\n".join(lines) + "\n")
    print("wrote tab_defenses")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("numbers", type=Path)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for make in (rq1, authority, frontier, detectors, table_asr, table_defenses):
        make(args.numbers, args.out)


if __name__ == "__main__":
    main()
