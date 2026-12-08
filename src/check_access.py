"""Check that the Hugging Face, Gemini and GitHub keys work (plan step 0.3).

Run in a Kaggle notebook with Internet on and the three secrets attached.
Locally it reads the same names from environment variables instead.
It never prints a key. The Gemini check lists models and sends no prompt.
"""
import json
import os
import urllib.error
import urllib.request

SECRET_NAMES = {"hf": "HF_TOKEN", "gemini": "GEMINI_API_KEY", "github": "GITHUB_TOKEN"}
PROMPT_GUARD = "meta-llama/Llama-Prompt-Guard-2-86M"
GITHUB_REPO = "26sudipta/cross-lingual-indirect-prompt-injection"


def get_secret(label: str) -> str | None:
    try:
        from kaggle_secrets import UserSecretsClient
        return UserSecretsClient().get_secret(label)
    except ImportError:  # not on Kaggle
        return os.environ.get(label)
    except Exception:  # on Kaggle, but the secret is missing or not attached
        return None


def check_hf(token: str) -> str:
    from huggingface_hub import hf_hub_download, whoami
    try:
        from huggingface_hub.errors import GatedRepoError
    except ImportError:  # older huggingface_hub
        from huggingface_hub.utils import GatedRepoError
    user = whoami(token=token)["name"]
    try:
        hf_hub_download(PROMPT_GUARD, "config.json", token=token)
        return f"logged in as {user}; Prompt Guard 2 access: approved"
    except GatedRepoError:
        return f"logged in as {user}; Prompt Guard 2 access: not yet approved (pending is normal)"


def check_gemini(key: str) -> str:
    from google import genai
    names = [m.name for m in genai.Client(api_key=key).models.list()]
    gemini = [n for n in names if "gemini" in n]
    return f"key works; {len(gemini)} Gemini models visible, e.g. {', '.join(gemini[:3])}"


def github_get(path: str, token: str) -> tuple[dict, str | None]:
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp), resp.headers.get("X-OAuth-Scopes")


def check_github(token: str) -> str:
    user, scopes = github_get("/user", token)
    note = f"logged in as {user['login']}"
    if scopes is not None:  # only classic tokens report scopes
        note += f"; classic token scopes: {scopes or 'none'}"
        if "delete_repo" in scopes or "admin" in scopes:
            note += "  <-- WARNING: more access than needed"
    try:
        repo, _ = github_get(f"/repos/{GITHUB_REPO}", token)
        note += f"; repo found ({'private' if repo['private'] else 'PUBLIC: make it private'})"
    except urllib.error.HTTPError as err:
        if err.code != 404:
            raise
        note += "; repo not found (not created yet, or this token cannot see it)"
    return note


def main() -> None:
    checks = {"hf": check_hf, "gemini": check_gemini, "github": check_github}
    for name, check in checks.items():
        label = SECRET_NAMES[name]
        secret = get_secret(label)
        if not secret:
            print(f"[MISSING] {name}: no secret named {label} (check the label and that it is attached)")
            continue
        try:
            print(f"[OK]      {name}: {check(secret.strip())}")
        except Exception as err:  # report and go on to the next key
            print(f"[FAIL]    {name}: {type(err).__name__}: {str(err)[:200]}")


if __name__ == "__main__":
    main()
