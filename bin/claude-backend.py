#!/usr/bin/env python3
"""Muse backend driver: run Claude Code with the Tryton method mods loaded.

Muse is the backend. Claude Code is the fast terminal worker. This driver
builds one `claude -p` command per run: the required mods from mods.json,
the Trytond surface MCP server, the governing system prompt, and a JSONL
receipt. No secrets are read from files or written to logs; the Anthropic
API key comes from the ANTHROPIC_API_KEY environment variable only.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
MODS_JSON = REPO_ROOT / "mods.json"
SYSTEM_PROMPT = REPO_ROOT / "tryton-system-prompt.md"
RECEIPT_DIR = REPO_ROOT / "receipts"

SURFACE_PYTHON = "/home/hatch/workspace/tryton-surface-test/.venv/bin/python"
SURFACE_SERVER = "/home/hatch/workspace/tryton-surface-test/trytond_patch_mcp.py"
SURFACE_ENV_DEFAULTS = {
    "TRYTOND_CONFIG": "/home/hatch/workspace/tryton-surface-test/trytond.conf",
    "TRYTOND_DB": "trytond_agent",
    "TRYTOND_USER_ID": "1",
    "SURFACES_DIR": "/home/hatch/workspace/tryton-surface-test/surfaces",
}

AUTH_INSTRUCTION = (
    "ANTHROPIC_API_KEY is not set. Get a key at "
    "https://platform.claude.com/settings/keys (Console > Settings > API keys, "
    "it starts sk-ant- and is shown once), then export ANTHROPIC_API_KEY in "
    "the shell that runs this driver. The key never goes in a file, an "
    "argument, or a log."
)


def fail(message, code=2):
    print(f"claude-backend: {message}", file=sys.stderr)
    sys.exit(code)


def load_manifest():
    if not MODS_JSON.exists():
        fail(f"mods.json missing: {MODS_JSON}")
    with open(MODS_JSON, encoding="utf-8") as f:
        return json.load(f)


def plugin_dirs(manifest, clones_root, wanted):
    dirs = []
    for mod in manifest["mods"]:
        if wanted is not None and mod["name"] not in wanted:
            continue
        if not mod.get("include", True):
            continue
        path = Path(clones_root) / mod["plugin_dir"]
        if not path.is_dir():
            fail(f"plugin dir missing: {path} (mod {mod['name']}; "
                 f"re-clone {mod['source']} at pin {mod['pin']})")
        dirs.append((mod["name"], path))
    if not dirs:
        fail("no mods selected; check --mods and mods.json")
    return dirs


def validate_mods(manifest, clones_root, wanted):
    ok = True
    for mod in manifest["mods"]:
        if wanted is not None and mod["name"] not in wanted:
            continue
        if not mod.get("include", True):
            print(f"SKIP {mod['name']}: {mod['validation']}")
            continue
        path = Path(clones_root) / mod["plugin_dir"]
        if not path.is_dir():
            print(f"FAIL {mod['name']}: plugin dir missing: {path}")
            ok = False
            continue
        proc = subprocess.run(
            ["claude", "plugin", "validate", str(path)],
            capture_output=True, text=True, timeout=120)
        status = "PASS" if proc.returncode == 0 else "FAIL"
        detail = ""
        if proc.returncode != 0:
            detail = " " + (proc.stdout + proc.stderr).strip().splitlines()[-1][:200]
        print(f"{status} {mod['name']}{detail}")
        ok = ok and proc.returncode == 0
    return 0 if ok else 1


def build_mcp_config():
    env = {k: os.environ.get(k, v) for k, v in SURFACE_ENV_DEFAULTS.items()}
    config = {"mcpServers": {"trytond-surface": {
        "command": SURFACE_PYTHON,
        "args": [SURFACE_SERVER],
        "env": env,
    }}}
    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".mcp.json", delete=False, encoding="utf-8")
    json.dump(config, tmp)
    tmp.close()
    return tmp.name


def write_receipt(run_id, prompt, mods, model, code, started, error=None):
    RECEIPT_DIR.mkdir(parents=True, exist_ok=True)
    entry = {
        "run_id": run_id,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(started)),
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "mods": mods,
        "model": model,
        "exit_code": code,
        "duration_ms": int((time.time() - started) * 1000),
        "error": error,
    }
    with open(RECEIPT_DIR / "receipts.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return RECEIPT_DIR / "receipts.jsonl"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", nargs="?", help="frozen brief for the run")
    parser.add_argument("--prompt-file", help="read the brief from a file")
    parser.add_argument("--mods", help="comma-separated mod names; default: all included in mods.json")
    parser.add_argument("--clones-root", default=str(Path.home() / "workspace" / "claude-mods"))
    parser.add_argument("--workdir", default=os.getcwd(), help="directory the session may access")
    parser.add_argument("--model", default=None, help="Claude model for the run")
    parser.add_argument("--timeout", type=int, default=600, help="seconds before the run is killed")
    parser.add_argument("--format", choices=["json", "stream-json"], default="json")
    parser.add_argument("--no-surface", action="store_true", help="do not attach the Trytond surface MCP")
    parser.add_argument("--dry-run", action="store_true", help="print the claude command, do not run it")
    parser.add_argument("--validate-mods", action="store_true", help="validate the mod dirs and exit")
    args = parser.parse_args()

    manifest = load_manifest()
    wanted = set(args.mods.split(",")) if args.mods else None

    if args.validate_mods:
        sys.exit(validate_mods(manifest, args.clones_root, wanted))

    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    elif args.prompt:
        prompt = args.prompt
    else:
        fail("give a prompt, or --prompt-file, or --validate-mods")

    if not SYSTEM_PROMPT.exists():
        fail(f"system prompt missing: {SYSTEM_PROMPT}")
    if not shutil_which("claude"):
        fail("claude binary not found; npm install -g @anthropic-ai/claude-code")

    dirs = plugin_dirs(manifest, args.clones_root, wanted)

    cmd = ["claude", "-p", prompt, "--output-format", args.format]
    if args.model:
        cmd += ["--model", args.model]
    cmd += ["--add-dir", args.workdir]
    cmd += ["--add-dir", SURFACE_ENV_DEFAULTS["SURFACES_DIR"]]
    cmd += ["--append-system-prompt-file", str(SYSTEM_PROMPT)]
    mcp_tmp = None
    if not args.no_surface:
        mcp_tmp = build_mcp_config()
        cmd += ["--mcp-config", mcp_tmp]
    for _, path in dirs:
        cmd += ["--plugin-dir", str(path)]

    if args.dry_run:
        print(" ".join(cmd))
        if mcp_tmp:
            os.unlink(mcp_tmp)
        return 0

    if not os.environ.get("ANTHROPIC_API_KEY"):
        if mcp_tmp:
            os.unlink(mcp_tmp)
        fail(AUTH_INSTRUCTION)

    run_id = uuid.uuid4().hex[:12]
    started = time.time()
    mod_names = [name for name, _ in dirs]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=args.timeout)
        sys.stdout.write(proc.stdout)
        if proc.stderr:
            sys.stderr.write(proc.stderr)
        receipt = write_receipt(run_id, prompt, mod_names, args.model,
                                proc.returncode, started)
        print(f"claude-backend: receipt {receipt} run {run_id} "
              f"exit {proc.returncode}", file=sys.stderr)
        return proc.returncode
    except subprocess.TimeoutExpired:
        receipt = write_receipt(run_id, prompt, mod_names, args.model,
                                None, started, error="timeout")
        print(f"claude-backend: run {run_id} killed after {args.timeout}s; "
              f"receipt {receipt}", file=sys.stderr)
        return 124
    finally:
        if mcp_tmp and os.path.exists(mcp_tmp):
            os.unlink(mcp_tmp)


def shutil_which(name):
    import shutil
    return shutil.which(name)


if __name__ == "__main__":
    sys.exit(main())
