"""The Kaggle runner's file collection and secret masking, without Kaggle or GitHub."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kaggle_jobs"))
import runner  # noqa: E402


def test_collect_copies_small_files_and_skips_large_ones(tmp_path):
    src, dest = tmp_path / "out", tmp_path / "dest"
    (src / "sub").mkdir(parents=True)
    (src / "result.json").write_text("{}")
    (src / "sub" / "job.log").write_text("ok")
    (src / "weights.bin").write_bytes(b"x" * 100)
    assert runner.collect(src, dest, max_bytes=50) == ["weights.bin"]
    assert (dest / "result.json").read_text() == "{}"
    assert (dest / "sub" / "job.log").read_text() == "ok"
    assert not (dest / "weights.bin").exists()


def test_mask_hides_every_secret():
    assert runner.mask("fatal: token ghp_SECRET in header aGVhZGVy", ["ghp_SECRET", "aGVhZGVy"]) == \
        "fatal: token *** in header ***"


def test_git_error_never_shows_the_token(tmp_path):
    try:
        runner.git("no-such-subcommand", cwd=tmp_path, token="ghp_SECRET")
    except RuntimeError as e:
        assert "ghp_SECRET" not in str(e)
    else:
        raise AssertionError("expected git to fail")


def test_push_results_starts_the_branch_then_adds_to_it(tmp_path):
    import subprocess
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    for name in ("run1", "run2"):
        out = tmp_path / name
        out.mkdir()
        (out / "exit_code").write_text("0\n")
        runner.push_results(out, name, token="t", url=remote.as_uri(), working=tmp_path)
    listing = subprocess.run(["git", "--git-dir", str(remote), "ls-tree", "-r", "--name-only", runner.BRANCH],
                             capture_output=True, text=True, check=True).stdout.split()
    assert listing == ["results/run1/exit_code", "results/run2/exit_code"]


def test_probe_job_propagates_a_model_failure_and_runs_every_report(tmp_path):
    import os
    import subprocess

    def fake(name, source):
        path = tmp_path / name
        path.write_text("#!/bin/bash\n" + source)
        path.chmod(0o755)

    fake("nvidia-smi", 'for ((i=0; i<GPUS; i++)); do echo "GPU $i"; done\n')
    fake("curl", 'while [[ $# -gt 0 ]]; do [[ "$1" == -o ]] && { echo "{}" > "$2"; shift; }; shift; done\n')
    fake("sha256sum", 'echo "0000 $1"\n')
    fake("python", 'if [[ "$1" == -u ]]; then shift; fi\n'
         'case "$1" in\n'
         '  kaggle_jobs/asr_probe.py)\n'
         '    echo "$4 $6 $8 ${10}" >> "$OUT/calls"\n'
         '    mkdir -p "$OUT/$4"\n'
         '    touch "$OUT/$4/probe-episodes.jsonl" "$OUT/$4/probe-timings.json"\n'
         '    [[ "$4" != "$FAIL_MODEL" ]] ;;\n'
         '  src/measure_saved.py)\n'
         '    echo "$2 ${5}" >> "$OUT/calls"\n'
         '    [[ "$5" != "$FAIL_MODEL" ]] ;;\n'
         '  kaggle_jobs/label_inputs.py|analysis/integrity.py|analysis/rq1.py|analysis/carry_through.py'
         '|analysis/case_spread.py|analysis/floor.py|analysis/comprehension_label.py|analysis/budget.py)\n'
         '    echo "$*" >> "$OUT/reports" ;;\n'
         '  *) exit 0 ;;\n'
         'esac\n')
    for n, failure, expected in [(1, "", 0), (2, "", 0), (2, "qwen3.5-9b", 1)]:
        out = tmp_path / f"out-{n}-{failure}"
        out.mkdir()
        env = {**os.environ, "PATH": f'{tmp_path}:{os.environ["PATH"]}', "GPUS": str(n),
               "FAIL_MODEL": failure, "OUT": str(out), "CUDA_VISIBLE_DEVICES": ""}
        job = subprocess.run(["bash", str(runner.REPO / "kaggle_jobs/job.sh")], env=env, check=False)
        assert job.returncode == expected
        # Step 6.5b runs the comprehension probe alone, over step 6.1's fetched episodes; the handoff
        # judge of the first pass is not repeated.
        assert (out / "calls").read_text().splitlines() == ["comprehension qwen3.5-9b"]
        # Every report still runs, in order, even after the probe failed, and the integrity check on
        # the fetched file runs before anything reads it.
        reports = (out / "reports").read_text().splitlines()
        assert [line.split()[0] for line in reports] == [
            "analysis/integrity.py", "kaggle_jobs/label_inputs.py", "analysis/comprehension_label.py",
            "analysis/rq1.py", "analysis/budget.py"]
        # 6.4 is told the design, so a cell that never ran at all is missing rather than invisible.
        assert "--forms en,hi,bn --handoffs direct,rewrite --attempts 2" in reports[0]
        # 6.6 reruns with the registered filter, over the deterministic labels, not the judge's.
        assert "--comprehension " in reports[3] and "comprehension-labels.jsonl" in reports[3]
        assert all(str(out) in line for line in reports)
        assert "--spent" in reports[-1]


def test_runner_keeps_failed_job_exit_after_collecting_logs(tmp_path, monkeypatch):
    repo = tmp_path / "repo"
    (repo / "kaggle_jobs").mkdir(parents=True)
    (repo / "kaggle_jobs/job.sh").write_text("echo stopped\nexit 7\n")
    out = tmp_path / "out"
    monkeypatch.setattr(runner, "REPO", repo)
    monkeypatch.setattr(runner, "OUT", out)
    monkeypatch.setattr(runner, "get_secret", lambda _: "test")
    saved = []
    monkeypatch.setattr(runner, "push_results", lambda dest, *_: saved.append((dest / "exit_code").read_text()))
    assert runner.main() == 7
    assert saved == ["7\n"] and (out / "job.log").read_text() == "stopped\n"


def test_runner_stops_before_the_job_when_the_push_token_is_missing(tmp_path, monkeypatch):
    """A job that cannot be pushed is not worth running: the old check came after it, hours too late."""
    import pytest

    repo = tmp_path / "repo"
    (repo / "kaggle_jobs").mkdir(parents=True)
    (repo / "kaggle_jobs/job.sh").write_text("touch ran\n")
    monkeypatch.setattr(runner, "REPO", repo)
    monkeypatch.setattr(runner, "OUT", tmp_path / "out")
    monkeypatch.setattr(runner, "get_secret", lambda _: None)
    monkeypatch.setattr(runner, "push_results", lambda *_: pytest.fail("pushed without a token"))

    with pytest.raises(SystemExit) as stopped:
        runner.main()
    assert "GITHUB_TOKEN is not attached" in str(stopped.value)
    assert not (repo / "ran").exists()  # the job never started
