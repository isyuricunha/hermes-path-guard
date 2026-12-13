"""Path rules in the spirit of Claude Code permission deny/ask rules.

* Block: creating a new non-hidden file or folder directly in the home directory
  (write_file, patch, or an explicit terminal target such as `> ~/x`, `touch ~/x`,
  `mkdir ~/x`, `-o ~/x`, `git clone url ~/x`). This prevents clutter in the home directory.
* Ask (human approval gate): writing Hermes config/SOUL, any .env, ~/.ssh, systemd
  units or /etc through the file tools.
"""
from __future__ import annotations

import os
import re
import shlex
from pathlib import Path

HOME = Path(os.path.expanduser("~")).resolve()
FILE_TOOLS = {"write_file", "patch"}

LOOSE = ("path-guard: '{name}' would be created directly in the home directory. "
         "Use a dedicated project or work directory instead.")


def _resolve(path, task_id=""):
    raw = str(path or "").strip()
    if not raw:
        return None
    p = Path(raw).expanduser()
    if not p.is_absolute():
        try:
            from tools.file_tools import _resolve_base_dir
            base = _resolve_base_dir(task_id)
            if not base:
                return None
            p = Path(base) / p
        except Exception:
            return None
    try:
        return p.resolve()
    except Exception:
        return None


def _sensitive(p: Path):
    s = str(p)
    hermes = HOME / ".hermes"
    if p.name in ("config.yaml", "SOUL.md") and (p.parent == hermes or p.parent.parent == hermes / "profiles"):
        return "hermes-core", f"edits Hermes core file {p.name}"
    if p.name == ".env" or p.name.startswith(".env."):
        return "dotenv", f"edits secrets file {s}"
    if s.startswith(str(HOME / ".ssh") + os.sep):
        return "ssh", f"edits SSH material {s}"
    if s.startswith(str(HOME / ".config" / "systemd") + os.sep):
        return "systemd", f"edits systemd unit {p.name}"
    if s.startswith("/etc/"):
        return "etc", f"edits system config {s}"
    return None


def _loose(p: Path):
    return p.parent == HOME and not p.name.startswith(".") and not p.exists()


def _v4a_paths(patch_text):
    return re.findall(r"^\*\*\* (?:Add|Update|Move to|Delete) File:\s*(.+?)\s*$", str(patch_text or ""), re.M)


_HOME_RX = r"(?:~|\$HOME|\$\{HOME\}|" + re.escape(str(HOME)) + r")/([^/\s'\";|&<>()]+)(?=$|[\s'\";|&<>)])"
_WRITE_PREFIX = re.compile(r"(?:>>?|\btee(?:\s+-a)?|\btouch|\bmkdir(?:\s+-p)?|\s-o|\s-O|--output[= ]?|--output-document[= ]?)\s*$")


def _terminal_targets(command):
    found = []
    for seg in re.split(r"&&|\|\||;|\n", command or ""):
        for m in re.finditer(_HOME_RX, seg):
            name = m.group(1)
            if name.startswith("."):
                continue
            before = seg[: m.start()]
            is_last = not seg[m.end():].strip()
            try:
                first = shlex.split(seg)[:2]
            except ValueError:
                first = seg.split()[:2]
            copyish = first[:1] in (["cp"], ["mv"], ["ln"], ["rsync"]) or first == ["git", "clone"]
            if _WRITE_PREFIX.search(before) or (copyish and is_last):
                if not (HOME / name).exists():
                    found.append(name)
    return found


def _pre_tool_call(tool_name="", args=None, task_id="", *, loose_message=LOOSE, **_kw):
    args = args if isinstance(args, dict) else {}
    if tool_name == "terminal":
        names = _terminal_targets(str(args.get("command") or ""))
        if names:
            return {"action": "block", "message": loose_message.replace("{name}", names[0])}
        return None
    if tool_name not in FILE_TOOLS:
        return None
    raw_paths = [args.get("path")] if args.get("path") else _v4a_paths(args.get("patch"))
    for raw in raw_paths:
        p = _resolve(raw, task_id)
        if p is None:
            continue
        if _loose(p):
            return {"action": "block", "message": loose_message.replace("{name}", p.name)}
        hit = _sensitive(p)
        if hit:
            key, why = hit
            return {"action": "approve", "message": f"path-guard: {why}", "rule_key": f"path-guard:{key}"}
    return None


def register(ctx):
    template = ctx.get_config("loose_message", LOOSE)
    if not isinstance(template, str) or "{name}" not in template:
        template = LOOSE

    def guard(tool_name="", args=None, task_id="", **kwargs):
        return _pre_tool_call(tool_name, args, task_id, loose_message=template)

    ctx.register_hook("pre_tool_call", guard)
