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
