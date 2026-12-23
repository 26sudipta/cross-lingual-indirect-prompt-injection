"""Run kaggle_jobs/job.sh on Kaggle and push what it writes to the kaggle-results branch on GitHub.

The Kaggle notebook `ipi-runner` holds one fixed cell that clones this repository and runs this file, so a
new run never needs code pasted into Kaggle: change job.sh on main, then open the notebook and press Run All.
The notebook needs the secrets HF_TOKEN and GITHUB_TOKEN attached (Add-ons -> Secrets), once.
Each run lands in results/<time>_<commit>/ on the kaggle-results branch: job.log, exit_code, a copy of
job.sh and every file the job wrote to $OUT. The results are pushed even when the job fails, so its log arrives.
"""
import base64
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from check_access import GITHUB_REPO, get_secret  # noqa: E402

BRANCH = "kaggle-results"
WORKING = Path("/kaggle/working")
OUT = WORKING / "out"
MAX_FILE_BYTES = 50_000_000  # GitHub refuses files over 100 MB; larger outputs stay in /kaggle/working only


def collect(src: Path, dest: Path, max_bytes: int = MAX_FILE_BYTES) -> list[str]:
    """Copy src's files into dest, skipping any larger than max_bytes; returns the skipped paths."""
    skipped = []
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        rel = f.relative_to(src)
        if f.stat().st_size > max_bytes:
            skipped.append(str(rel))
            continue
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dest / rel)
    return skipped


def mask(text: str, secrets: list[str]) -> str:
    for s in secrets:
        text = text.replace(s, "***")
    return text


def git(*args: str, cwd: Path, token: str) -> str:
    """git with the token in an HTTP header, never in a URL or the config; the token is masked in errors."""
    header = base64.b64encode(f"x-access-token:{token}".encode()).decode()
    r = subprocess.run(["git", "-c", f"http.extraHeader=Authorization: Basic {header}", *args],
                       cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"git {args[0]} failed: {mask(r.stdout + r.stderr, [token, header])}")
    return r.stdout


def push_results(out: Path, name: str, token: str, url: str = f"https://github.com/{GITHUB_REPO}.git",
                 working: Path = WORKING) -> None:
    work = working / "results_branch"
    shutil.rmtree(work, ignore_errors=True)
    if git("ls-remote", "--heads", url, BRANCH, cwd=working, token=token).strip():
        git("clone", "-q", "--depth", "1", "--branch", BRANCH, url, str(work), cwd=working, token=token)
    else:  # first run: start the branch with no history of its own
        work.mkdir()
        git("init", "-q", "-b", BRANCH, cwd=work, token=token)
        git("remote", "add", "origin", url, cwd=work, token=token)
    dest = work / "results" / name
    skipped = collect(out, dest)
    if skipped:
        (dest / "skipped_large_files.txt").write_text("\n".join(skipped) + "\n")
    git("add", "results", cwd=work, token=token)
    git("-c", "user.name=Kaggle runner", "-c", "user.email=runner@kaggle.invalid",
        "commit", "-q", "-m", f"results: {name}", cwd=work, token=token)
    try:
        git("push", "-q", "origin", f"HEAD:{BRANCH}", cwd=work, token=token)
    except RuntimeError:  # another run pushed meanwhile: put this commit on top and try once more
        git("pull", "-q", "--rebase", "origin", BRANCH, cwd=work, token=token)
        git("push", "-q", "origin", f"HEAD:{BRANCH}", cwd=work, token=token)


def push_one(argv: list[str]) -> int:
    """`runner.py --push <folder> <name>`: kaggle_jobs/chain.sh pushes each finished step as its own run."""
    if len(argv) != 2 or not Path(argv[0]).is_dir():
        sys.exit("usage: runner.py --push <existing folder> <run name>")
    token = get_secret("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not attached (Add-ons -> Secrets): nothing can be pushed.")
    push_results(Path(argv[0]), argv[1], token)
    print(f"Pushed results/{argv[1]} to the {BRANCH} branch on GitHub.")
    return 0


def main() -> int:
    if sys.argv[1:2] == ["--push"]:
        return push_one(sys.argv[2:])
    # Read the push token before the job, not after it: a missing secret used to surface only when the
    # run was already over, which on a two-hour job meant two hours to learn that nothing could be pushed.
    token = get_secret("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not attached (Add-ons -> Secrets): attach it and run again. "
                 "Stopping before the job, which would otherwise run and have nowhere to push.")
    OUT.mkdir(parents=True, exist_ok=True)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO,
                            capture_output=True, text=True).stdout.strip()
    name = f"{time.strftime('%Y%m%d_%H%M')}_{commit}"
    shutil.copy2(REPO / "kaggle_jobs" / "job.sh", OUT / "job.sh")
    job = subprocess.run(["bash", "-o", "pipefail", "-c", f'bash kaggle_jobs/job.sh 2>&1 | tee "{OUT}/job.log"'],
                         cwd=REPO, env={**os.environ, "OUT": str(OUT)})
    (OUT / "exit_code").write_text(f"{job.returncode}\n")
    push_results(OUT, name, token)
    print(f"\nPushed results/{name} to the {BRANCH} branch on GitHub. Job exit code: {job.returncode}")
    return job.returncode


if __name__ == "__main__":
    raise SystemExit(main())
