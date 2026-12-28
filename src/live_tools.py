import os
import re
import requests
from langchain_core.tools import tool

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
VERCEL_TOKEN = os.getenv("VERCEL_TOKEN", "")


def sanitize_text(text: str) -> str:
    """Mask common API keys, bearer tokens, and secrets before returning to the LLM."""
    text = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9\-._~+/]+=*", r"\1[REDACTED]", text)
    text = re.sub(
        r"(?i)(api[_-]?key|token|secret|password)\s*[:=]\s*['\"]?[^\s'\"]+['\"]?",
        r"\1=[REDACTED]",
        text,
    )
    text = re.sub(r"\b(sk-|AIza|ghp_|vcp_)[A-Za-z0-9_\-]{10,}\b", "[REDACTED_TOKEN]", text)
    return text


@tool
def check_live_endpoint(url: str) -> str:
    """READ-ONLY: Probe a live deployed URL and return its HTTP status and response snippet."""
    try:
        resp = requests.get(url, timeout=10)
        body = sanitize_text(resp.text[:500])
        return f"URL: {url}\nStatus: {resp.status_code}\nSnippet: {body}"
    except Exception as e:
        return f"URL: {url}\nProbe failed: {sanitize_text(str(e))}"


@tool
def get_github_recent_commits(repo: str, limit: int = 5) -> str:
    """READ-ONLY: Fetch recent commits from a GitHub repo (format: 'owner/repo')."""
    headers = {"Accept": "application/vnd.github+json"}
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"

    url = f"https://api.github.com/repos/{repo}/commits?per_page={limit}"
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code != 200:
            return f"GitHub API error ({resp.status_code}): {sanitize_text(resp.text[:300])}"
        commits = resp.json()
        lines = [
            f"- {c['sha'][:7]} | {c['commit']['author']['date']} | {c['commit']['message'].splitlines()[0]}"
            for c in commits
        ]
        return sanitize_text("\n".join(lines) or "No commits found.")
    except Exception as e:
        return f"GitHub fetch failed: {sanitize_text(str(e))}"


@tool
def get_vercel_env_keys(project_id: str) -> str:
    """READ-ONLY: List only the configured environment variable KEY names on Vercel (never values)."""
    if not VERCEL_TOKEN:
        return "VERCEL_TOKEN is not set in .env — cannot inspect Vercel env keys."

    headers = {"Authorization": f"Bearer {VERCEL_TOKEN}"}
    url = f"https://api.vercel.com/v9/projects/{project_id}/env"
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code != 200:
            return f"Vercel API error ({resp.status_code}): {sanitize_text(resp.text[:300])}"
        envs = resp.json().get("envs", [])
        keys = sorted({e.get("key", "") for e in envs if e.get("key")})
        return f"Configured Vercel env keys ({len(keys)}): {', '.join(keys) if keys else 'NONE (0 variables set)'}"
    except Exception as e:
        return f"Vercel fetch failed: {sanitize_text(str(e))}"


LIVE_READ_ONLY_TOOLS = [
    check_live_endpoint,
    get_github_recent_commits,
    get_vercel_env_keys,
]