import json
import os
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / ".local/bin/git-ac"


@pytest.fixture
def workspace(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "change.txt").write_text("work in progress")
    subprocess.run(["git", "add", "change.txt"], cwd=repo, check=True)
    binary = tmp_path / "fx"
    binary.write_text(
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "Path(os.environ['CAPTURE']).write_text(json.dumps({\n"
        "'args': sys.argv[1:], 'provider': os.environ.get('FX_PROVIDER'),\n"
        "'prompt': sys.stdin.read(), 'cwd': os.getcwd()}))\n"
        "print(os.environ['RESPONSE'])\n"
        "sys.exit(int(os.environ.get('EXIT_CODE', '0')))\n"
    )
    binary.chmod(0o755)
    env = {
        **os.environ,
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "FX_PROVIDER": "gateway",
        "CAPTURE": str(tmp_path / "capture.json"),
        "RESPONSE": json.dumps(
            {
                "exit_code": 0,
                "final_output": "fix: example",
                "output": "unwanted commentary",
                "tool_calls": [],
            }
        ),
        "NO_COLOR": "1",
    }
    return repo, env


def test_dry_run_uses_subscription_and_only_final_output(workspace):
    repo, env = workspace
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "-n", "-m", "gpt-6.2-sol"],
        check=False,
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "fix: example\n"
    capture = json.loads(Path(env["CAPTURE"]).read_text())
    assert capture["provider"] == "codex"
    assert "gpt-6.2-sol" in capture["args"]
    assert "--no-save" in capture["args"]
    assert "--json" in capture["args"]
    assert "work in progress" in capture["prompt"]
    assert capture["cwd"] != str(repo)
    assert (
        subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        == "change.txt\n"
    )
    assert (
        subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=repo,
            capture_output=True,
            check=False,
        ).returncode
        != 0
    )


RATE_LIMITED_FX_STUB = (
    f"#!{sys.executable}\n"
    "import sys, time\n"
    "print('[notice] Rate limited · HTTP 429 · usage_limit_reached:"
    " retrying request in 1s', file=sys.stderr, flush=True)\n"
    "time.sleep(120)\n"
)


@pytest.fixture
def rate_limited_fx(workspace, tmp_path):
    repo, env = workspace
    stub = Path(env["PATH"].split(":")[0]) / "fx"
    stub.write_text(RATE_LIMITED_FX_STUB)
    stub.chmod(0o755)
    return repo, env


def run_git_ac(repo, env, *flags):
    start = time.monotonic()
    result = subprocess.run(
        [sys.executable, str(SCRIPT), *flags],
        check=False,
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )
    return result, time.monotonic() - start


def test_explicit_paths_isolate_prompt_commit_and_index(workspace):
    repo, env = workspace
    env.update(
        GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.org",
        GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.org",
    )
    # The unrelated file has different staged and working-tree contents.
    (repo / "change.txt").write_text("unstaged edit")
    (repo / "selected file.txt").write_text("intended change")

    result, _ = run_git_ac(repo, env, "-y", "--", "selected file.txt")

    assert result.returncode == 0, result.stderr
    prompt = json.loads(Path(env["CAPTURE"]).read_text())["prompt"]
    assert "intended change" in prompt
    assert "work in progress" not in prompt
    assert "unstaged edit" not in prompt
    assert "change.txt" not in prompt
    assert subprocess.check_output(
        ["git", "ls-tree", "--name-only", "HEAD"], cwd=repo, text=True
    ) == "selected file.txt\n"
    assert subprocess.check_output(
        ["git", "show", ":change.txt"], cwd=repo, text=True
    ) == "work in progress"
    assert (repo / "change.txt").read_text() == "unstaged edit"


def test_unchanged_selection_skips_provider_with_unrelated_staging(workspace):
    repo, env = workspace
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.org",
         "commit", "-qm", "Initial file"], cwd=repo, check=True,
    )
    (repo / "other.txt").write_text("unrelated")
    subprocess.run(["git", "add", "other.txt"], cwd=repo, check=True)

    result, _ = run_git_ac(repo, env, "-n", "--", "change.txt")

    assert result.returncode == 1
    assert "No staged changes" in result.stderr
    assert not Path(env["CAPTURE"]).exists()


def assert_no_commit(repo):
    assert (
        subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=repo,
            capture_output=True,
            check=False,
        ).returncode
        != 0
    )
    assert (
        subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        == "change.txt\n"
    )


@pytest.mark.parametrize(
    "response,exit_code",
    [
        ('{"exit_code":1,"error":"private response"}', "1"),
        ('{"exit_code":0,"final_output":""}', "0"),
        ("not json", "0"),
        (
            '{"exit_code":0,"final_output":"message","tool_calls":[{"name":"shell"}]}',
            "0",
        ),
    ],
)
def test_explicit_model_failure_never_commits_or_falls_back(
    workspace, response, exit_code
):
    repo, env = workspace
    env.update(RESPONSE=response, EXIT_CODE=exit_code)
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "-y", "-m", "gpt-6.2-sol"],
        check=False,
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert "No commit was created" in result.stderr
    assert "fx login codex" in result.stderr
    assert "private response" not in result.stderr
    assert "Traceback" not in result.stderr
    assert "falling back" not in result.stderr
    assert (
        subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=repo,
            capture_output=True,
            check=False,
        ).returncode
        != 0
    )
    assert (
        subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=repo,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        == "change.txt\n"
    )


@contextmanager
def local_ollama_server(requests):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                json.dumps({"models": [{"name": "deepseek-v4.1-flash:cloud"}]}).encode()
            )

        def do_POST(self):
            requests.append(
                json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            )
            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                json.dumps(
                    {"choices": [{"message": {"content": "fix: fallback example"}}]}
                ).encode()
            )

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def test_rate_limited_fx_falls_back_immediately(rate_limited_fx):
    repo, env = rate_limited_fx
    requests = []
    with local_ollama_server(requests) as host:
        env.update(OLLAMA_HOST=host)
        result, elapsed = run_git_ac(repo, env, "-n")
    assert result.returncode == 0, result.stderr
    assert elapsed < 10
    assert result.stdout == "fix: fallback example\n"
    assert "falling back to Ollama" in result.stderr
    assert requests[0]["model"] == "deepseek-v4.1-flash:cloud"


def test_rate_limited_fx_with_explicit_model_fails_fast(rate_limited_fx):
    repo, env = rate_limited_fx
    result, elapsed = run_git_ac(repo, env, "-y", "-m", "gpt-6.2-sol")
    assert result.returncode == 1
    assert elapsed < 10
    assert "No commit was created" in result.stderr
    assert "Traceback" not in result.stderr
    assert_no_commit(repo)


def test_default_model_falls_back_to_ollama(workspace):
    repo, env = workspace
    requests = []
    with local_ollama_server(requests) as host:
        env.update(EXIT_CODE="1", OLLAMA_HOST=host)
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "-n"],
            check=False,
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
        )
    assert result.returncode == 0, result.stderr
    assert result.stdout == "fix: fallback example\n"
    assert "falling back to Ollama" in result.stderr
    assert requests[0]["model"] == "deepseek-v4.1-flash:cloud"
    assert "work in progress" in requests[0]["messages"][0]["content"]
