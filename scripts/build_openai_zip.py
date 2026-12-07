#!/usr/bin/env python3
"""Build the OpenAI Agent Plugins upload ZIP for Mind Your Now.

Usage: python3 scripts/build_openai_zip.py [repo-root]

The ZIP root holds plugin.json (copied from openai/plugin.json), a generated
mcp.json whose single server uses "type": "streamable-http", and the shared
README, LICENSE, skill and icon. The repo's own mcp.json (the Grok Bot file)
is read, never changed. It refuses an openai/plugin.json whose name is not the
OpenAI portal entry's package name or whose version is not above 1.0.0.
Python 3 standard library only.
"""

import json
import re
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
# The OpenAI portal entry "Mind Your Now" (plugin_asdk_app_694622e5feb88191bc240c9c49419746)
# already holds a package with this name, at version 1.0.0. The portal refuses a ZIP whose
# plugin.json names anything else, so never change it back to "mind-your-now" (MIN-1214).
# Keep these two constants and openai_package_problems in step with check_manifests.py.
OPENAI_PACKAGE_NAME = "app-694622e5feb88191bc240c9c49419746"
OPENAI_PORTAL_VERSION = (1, 0, 0)
VERSION_PATTERN = re.compile(r"([0-9]+)\.([0-9]+)\.([0-9]+)")  # used with fullmatch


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


def openai_package_problems(manifest):
    """Why the portal entry would refuse this OpenAI plugin.json; empty when it is fine."""
    problems = []
    name = manifest.get("name")
    if name != OPENAI_PACKAGE_NAME:
        problems.append(f"name is {name!r}, expected {OPENAI_PACKAGE_NAME!r} (the OpenAI portal entry's package name)")
    version = manifest.get("version")
    match = VERSION_PATTERN.fullmatch(version) if isinstance(version, str) else None
    portal = ".".join(str(part) for part in OPENAI_PORTAL_VERSION)
    if match is None:
        problems.append(f"version is {version!r}, expected MAJOR.MINOR.PATCH above {portal}")
    elif tuple(int(part) for part in match.groups()) <= OPENAI_PORTAL_VERSION:
        problems.append(f"version {version} must be greater than {portal}, the portal entry's current version")
    return problems


def check_manifest(root, manifest):
    for key in FORBIDDEN_MANIFEST_KEYS:
        if key in manifest:
            raise BuildError(f"openai/plugin.json must not name {key}")
    for icon in icon_paths(manifest):
        # Icon paths are relative to the ZIP root, which mirrors the repo root.
        if not (root / icon).is_file():
            raise BuildError(f"icon {icon} named in openai/plugin.json does not exist")
    problems = openai_package_problems(manifest)
    if problems:
        raise BuildError(f"openai/plugin.json: {problems[0]}")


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
