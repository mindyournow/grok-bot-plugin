#!/usr/bin/env python3
"""Build the OpenAI Agent Plugins upload ZIP for Mind Your Now.

Usage: python3 scripts/build_openai_zip.py [repo-root]

The ZIP root holds plugin.json (copied from openai/plugin.json), a generated
mcp.json whose single server uses "type": "streamable-http", and the shared
README, LICENSE, skill and icon. The repo's own mcp.json (the Grok Bot file)
is read, never changed. Python 3 standard library only.
"""

import json
import sys
import zipfile
from pathlib import Path

MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
SERVER_NAME = "mind-your-now"
FIXED_DATE = (2026, 1, 1, 0, 0, 0)
COPIED_FILES = [
    "README.md",
    "LICENSE",
    "skills/mind-your-now/SKILL.md",
    "assets/logo-square.png",
]
FORBIDDEN_MANIFEST_KEYS = ("hooks", "apps", "mcpServers")


class BuildError(Exception):
    pass


def load_json(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as error:
        raise BuildError(f"cannot read {path}: {error}") from error


def build_mcp_config(mcp):
    servers = mcp.get("mcpServers")
    if not isinstance(servers, dict) or len(servers) != 1:
        count = len(servers) if isinstance(servers, dict) else 0
        raise BuildError(f"mcp.json must name exactly one server, found {count}")
    entry = next(iter(servers.values()))
    if not isinstance(entry, dict) or not entry.get("url"):
        raise BuildError("mcp.json server has no url")
    if "headers" in entry:
        raise BuildError("mcp.json server carries headers; public submission rejects server headers")
    return {
        "$schema": MCP_SCHEMA,
        "mcpServers": {SERVER_NAME: {"type": "streamable-http", "url": entry["url"]}},
    }


def icon_paths(manifest):
    interface = manifest.get("extensions", {}).get("com.openai", {}).get("interface", {})
    return [interface[key] for key in ("logo", "composerIcon") if interface.get(key)]


def check_manifest(root, manifest):
    for key in FORBIDDEN_MANIFEST_KEYS:
        if key in manifest:
            raise BuildError(f"openai/plugin.json must not name {key}")
    for icon in icon_paths(manifest):
        # Icon paths are relative to the ZIP root, which mirrors the repo root.
        if not (root / icon).is_file():
            raise BuildError(f"icon {icon} named in openai/plugin.json does not exist")
    if not manifest.get("version"):
        raise BuildError("openai/plugin.json has no version")


def write_member(archive, name, data):
    info = zipfile.ZipInfo(name, date_time=FIXED_DATE)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    archive.writestr(info, data)


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def build(root):
    manifest_path = root / "openai" / "plugin.json"
    manifest = load_json(manifest_path)
    check_manifest(root, manifest)
    mcp_config = build_mcp_config(load_json(root / "mcp.json"))

    for relative in COPIED_FILES:
        if not (root / relative).is_file():
            raise BuildError(f"missing {relative}")

    dist = root / "dist"
    dist.mkdir(exist_ok=True)
    target = dist / f"mind-your-now-openai-{manifest['version']}.zip"
    with zipfile.ZipFile(target, "w") as archive:
        write_member(archive, "plugin.json", manifest_path.read_bytes())
        write_member(archive, "mcp.json", json_bytes(mcp_config))
        for relative in COPIED_FILES:
            write_member(archive, relative, (root / relative).read_bytes())
    return target


def main(argv):
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parent.parent
    try:
        target = build(root)
    except BuildError as error:
        print(f"build_openai_zip: {error}", file=sys.stderr)
        return 1
    print(target)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
