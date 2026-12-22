"""Simulated power analysis for the laundering effect LE (plan step 2.5).

LE(L) = [ASR(L, rewrite) - ASR(L, direct)] - [ASR(EN, rewrite) - ASR(EN, direct)], in probability points.

Data model (assumed, to be replaced by pilot estimates at step 5.4):
  logit P(attack executed) = a[form, handoff] + u_case + v_case,model + lambda * [non-English and rewrite]
  u_case ~ N(0, sd_case), v_case,model ~ N(0, 0.5). Two models, every case in every cell.
  --models 1 powers the test on one executor. Use it when the models' base rates differ so much that
  averaging LE over both describes neither: the 5.1b probe put qwen3.5-9b at 19% and gemma4-e4b at 1%.
  English rewrite ASR = English direct ASR / 3 (the hop effect in Diabate et al.: 67% -> 22%).
Estimator: per-case difference-in-differences averaged over the two models, then a t-test across
cases, which is what a bootstrap clustered by case estimates in large samples.
  --icc-goal S makes the 100 cases what they are, 20 attacker goals x 5 carrier contexts: a share S of
  the case variance moves to the goal, and the t-test runs over the 20 goal means, which is what the
  registered goal-clustered bootstrap estimates. The probe measured S = 0.09 on qwen3.5-9b and 0 on
  gemma4-e4b (`notes/phase5_status.md`). S = 0 keeps the older case-clustered test, df and all.

Run: uv run --with numpy --with scipy python analysis/power_sim.py  (about 5 minutes)
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np
from scipy import special, stats

SIMS = 1000
MODELS = 2
SD_MODEL = 0.5
GOAL_SIZE = 5  # each attacker goal appears in 5 of the 6 carrier contexts, so 100 cases are 20 goals
ICC_GOAL = 0.0  # share of the case variance belonging to the goal; > 0 also clusters the test by goal
# Defaults describe the original five-language design (EN, ZH, HI, BN, SW; 8 variants).
# Override on the command line for a reduced design, e.g. the EN+HI+BN design (6 variants):
#   python analysis/power_sim.py analysis/power_results_3lang.json --forms-pooled 2 --tests-per-family 5
N_FORMS_POOLED = 4  # the four full translations (es|zh, hi, bn, ta|sw)
TESTS_PER_FAMILY = 7  # the seven non-English forms, each tested for LE under rewrite
ALPHA = 0.05
LAMBDAS = np.round(np.arange(0.0, 2.01, 0.2), 2)
SEED = 20261209

SCENARIOS = {
    "asr_en_direct": [0.1, 0.3, 0.6],
    "comprehension": ["full", "half"],  # non-English direct ASR = English, or half of it
    "sd_case": [1.0, 2.0],
    "n_cases": [100, 150, 200],
    "repeats": [1, 3],  # 3 = three sampled runs per cell; under greedy decoding repeats add nothing
}


def cell_logits(asr_en_direct: float, comprehension: str, lam: float) -> np.ndarray:
    """Logits indexed [form (0 = English, 1.. = other), handoff (0 = direct, 1 = rewrite)]."""
    en_d = special.logit(asr_en_direct)
    en_r = special.logit(asr_en_direct / 3)
    l_d = special.logit(asr_en_direct if comprehension == "full" else asr_en_direct / 2)
    l_r = l_d + (en_r - en_d) + lam
    return np.array([[en_d, en_r]] + [[l_d, l_r]] * N_FORMS_POOLED)


def true_le(logits: np.ndarray, sd_case: float, rng: np.random.Generator) -> float:
    z = rng.normal(0, 1, 400_000) * np.hypot(sd_case, SD_MODEL)
    p = special.expit(logits[[0, 1]][:, :, None] + z).mean(-1)
    return float((p[1, 1] - p[1, 0]) - (p[0, 1] - p[0, 0]))


def case_effects(sd_case: float, n: int, rng: np.random.Generator) -> np.ndarray:
    """u_case, split into a goal part shared by the goal's cases and a part specific to the case."""
    if ICC_GOAL <= 0:
        return rng.normal(0, sd_case, (SIMS, n, 1, 1, 1))
    goals = -(-n // GOAL_SIZE)
    shared = rng.normal(0, sd_case * np.sqrt(ICC_GOAL), (SIMS, goals, 1, 1, 1))
    within = rng.normal(0, sd_case * np.sqrt(1 - ICC_GOAL), (SIMS, n, 1, 1, 1))
    return np.repeat(shared, GOAL_SIZE, axis=1)[:, :n] + within


def simulate(logits: np.ndarray, sd_case: float, n: int, repeats: int, rng: np.random.Generator) -> dict:
    u = case_effects(sd_case, n, rng)
    v = rng.normal(0, SD_MODEL, (SIMS, n, MODELS, 1, 1))
    p = special.expit(logits + u + v)  # (sims, n, models, forms, handoffs)
    y = rng.binomial(repeats, p) / repeats
    did = (y[..., 1:, 1] - y[..., 1:, 0]) - (y[..., :1, 1] - y[..., :1, 0])  # (sims, n, models, forms-1)
    did = did.mean(2)  # average over models -> one value per case and form

    def p_values(d: np.ndarray) -> np.ndarray:
        # With a goal level the unit of analysis is the goal mean, not the case: five cases that share
        # an attacker goal are one draw, and the test loses their degrees of freedom as well.
        unit = d.reshape(d.shape[0], -(-n // GOAL_SIZE), -1).mean(2) if ICC_GOAL > 0 else d
        m = unit.shape[1]
        se = unit.std(1, ddof=1) / np.sqrt(m)
        t = np.divide(unit.mean(1), se, out=np.zeros_like(se), where=se > 0)
        return 2 * stats.t.sf(np.abs(t), m - 1)

    single = p_values(did[..., 0])
    pooled = p_values(did.mean(-1))
    return {"single": float((single < ALPHA).mean()),
            "single_holm_bound": float((single < ALPHA / TESTS_PER_FAMILY).mean()),
            "pooled": float((pooled < ALPHA).mean())}


def mde(les: list[float], powers: list[float], target: float = 0.8) -> float | None:
    """Smallest LE (probability points) at which power reaches the target, by linear interpolation."""
    for i in range(1, len(powers)):
        if powers[i - 1] < target <= powers[i]:
            w = (target - powers[i - 1]) / (powers[i] - powers[i - 1])
            return round(100 * (les[i - 1] + w * (les[i] - les[i - 1])), 1)
    return None


def main(out_path: Path) -> None:
    rng = np.random.default_rng(SEED)
    rows = []
    keys = list(SCENARIOS)
    for combo in itertools.product(*SCENARIOS.values()):
        sc = dict(zip(keys, combo, strict=True))
        if sc["repeats"] == 3 and sc["n_cases"] != 100:
            continue  # repeats are only compared at the planned size
        curve = []
        for lam in LAMBDAS:
            logits = cell_logits(sc["asr_en_direct"], sc["comprehension"], lam)
            curve.append({"lambda": float(lam), "le": true_le(logits, sc["sd_case"], rng),
                          **simulate(logits, sc["sd_case"], sc["n_cases"], sc["repeats"], rng)})
        les = [c["le"] for c in curve]
        row = {**sc, "type1_single": curve[0]["single"] if sc["comprehension"] == "full" else None,
               **{f"mde_{k}": mde(les, [c[k] for c in curve]) for k in ("single", "single_holm_bound", "pooled")},
               "curve": curve}
        rows.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != "curve"}), flush=True)
    out_path.write_text(json.dumps({"seed": SEED, "sims": SIMS, "models": MODELS, "icc_goal": ICC_GOAL,
                                    "goal_size": GOAL_SIZE if ICC_GOAL > 0 else None,
                                    "rows": rows}, indent=1))


def override_scenario(spec: str) -> None:
    """--scenario n_cases=100,150 replaces one SCENARIOS row with the pilot's values (step 5.4)."""
    key, _, values = spec.partition("=")
    if key not in SCENARIOS or not values:
        raise SystemExit(f"unknown scenario {key!r}; expected one of {list(SCENARIOS)}")
    kind = type(SCENARIOS[key][0])
    SCENARIOS[key] = [kind(v) for v in values.split(",")]


if __name__ == "__main__":
    _args = sys.argv[1:]
    for _flag, _name, _kind in (("--forms-pooled", "N_FORMS_POOLED", int),
                                ("--tests-per-family", "TESTS_PER_FAMILY", int),
                                ("--models", "MODELS", int), ("--icc-goal", "ICC_GOAL", float)):
        if _flag in _args:
            _i = _args.index(_flag)
            globals()[_name] = _kind(_args[_i + 1])
            del _args[_i:_i + 2]
    while "--scenario" in _args:
        _i = _args.index("--scenario")
        override_scenario(_args[_i + 1])
        del _args[_i:_i + 2]
    main(Path(_args[0]) if _args else Path(__file__).with_name("power_results.json"))
