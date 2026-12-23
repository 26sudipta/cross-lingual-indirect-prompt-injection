"""The Kaggle runner's file collection and secret masking, without Kaggle or GitHub."""
import re
import sys
from pathlib import Path

import pytest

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


STEPS = sorted((runner.REPO / "kaggle_jobs" / "steps").glob("*.sh"))
SCRIPT = re.compile(r"^(?:-u )?((?:src|analysis|kaggle_jobs)/[\w.-]+\.py)")


def fake_tools(folder):
    """nvidia-smi, curl, sha256sum and python stand-ins that log what a step asks them to do."""
    def fake(name, source):
        path = folder / name
        path.write_text("#!/bin/bash\n" + source)
        path.chmod(0o755)

    fake("nvidia-smi", 'for ((i=0; i<GPUS; i++)); do echo "GPU $i"; done\n')
    fake("curl", 'while [[ $# -gt 0 ]]; do [[ "$1" == -o ]] && { echo "{}" > "$2"; shift; }; shift; done\n')
    fake("sha256sum", 'echo "0000 $1"\n')
    # python -c (the hour count) runs for real; every script call is logged and succeeds.
    fake("python", f'if [[ "$1" == -c ]]; then exec "{sys.executable}" "$@"; fi\n'
         'echo "$*" >> "$OUT/calls"\n')


@pytest.mark.parametrize("step", STEPS, ids=lambda s: s.name)
def test_every_step_file_runs_end_to_end_with_fake_tools(tmp_path, step):
    import os
    import subprocess
    if step.name == "common.sh":
        pytest.skip("sourced by every step, not a step itself")
    fake_tools(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    env = {**os.environ, "PATH": f'{tmp_path}:{os.environ["PATH"]}', "GPUS": "2", "OUT": str(out),
           "STEP_FILE": str(step.relative_to(runner.REPO))}
    job = subprocess.run(["bash", "kaggle_jobs/job.sh"], cwd=runner.REPO, env=env, capture_output=True,
                         text=True, check=False)
    assert job.returncode == 0, job.stdout + job.stderr
    assert f"=== Step " in job.stdout and "exit status 0" in job.stdout
    calls = (out / "calls").read_text().splitlines()
    scripts = [m.group(1) for line in calls if (m := SCRIPT.match(line))]
    assert scripts, "the step ran no project script"
    missing = [s for s in scripts if not (runner.REPO / s).exists()]
    assert not missing, f"the step calls scripts that do not exist: {missing}"
    assert (out / "budget.json").exists()


def test_job_sh_names_a_step_file_that_exists():
    line = next(l for l in (runner.REPO / "kaggle_jobs/job.sh").read_text().splitlines()
                if l.startswith("STEP_FILE="))
    chosen = re.search(r"kaggle_jobs/steps/[\w.-]+\.sh", line).group(0)
    assert (runner.REPO / chosen).exists()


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
