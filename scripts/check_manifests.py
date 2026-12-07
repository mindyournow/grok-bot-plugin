#!/usr/bin/env python3
"""Contract check for every Mind Your Now package format in this repo.

Usage: python3 scripts/check_manifests.py [repo-root]

Exits 0 when every rule holds, else 1 with one line per failure. The rules:
the Grok Bot, Claude, Gemini and Antigravity manifests share one name and
version; the OpenAI manifest carries the OpenAI portal entry's package name and
a version above 1.0.0; every MCP config names the one server with the one URL
(and the transport type its client expects); no top-level bin/ and no root
plugin.json; the OpenAI listing fields stay inside OpenAI's limits; the README
has real prose; no credential-looking text.
The Antigravity CLI manifest sits in .antigravity-plugin/plugin.json (its logo
file must exist), and its MCP file is mcp_config.json: one server keyed myn
holding only serverUrl.
Python 3 standard library only.
"""

import json
import re
import sys
import zipfile
from pathlib import Path

NAME = "mind-your-now"
SERVER_URL = "https://api.mindyournow.com/mcp"
ANTIGRAVITY_MANIFEST = ".antigravity-plugin/plugin.json"
ANTIGRAVITY_SERVER_KEY = "myn"  # short key: agy caps mcp_<plugin>_<server>_<tool> at 64 characters
SHARED_MANIFESTS = [
    ".cursor-plugin/plugin.json",
    ".claude-plugin/plugin.json",
    "gemini-extension.json",
    ANTIGRAVITY_MANIFEST,
]
OPENAI_MANIFEST = "openai/plugin.json"
# The OpenAI portal entry "Mind Your Now" (plugin_asdk_app_694622e5feb88191bc240c9c49419746)
# already holds a package with this name, at version 1.0.0. The portal refuses a ZIP whose
# plugin.json names anything else, so never change it back to "mind-your-now" (MIN-1214).
# Keep these two constants and openai_package_problems in step with build_openai_zip.py.
OPENAI_PACKAGE_NAME = "app-694622e5feb88191bc240c9c49419746"
OPENAI_PORTAL_VERSION = (1, 0, 0)
VERSION_PATTERN = re.compile(r"([0-9]+)\.([0-9]+)\.([0-9]+)")  # used with fullmatch
INTERFACE_LIMITS = {
    "displayName": 30,
    "shortDescription": 30,
    "longDescription": 4000,
    "developerName": 80,
}
INTERFACE_URLS = ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL")
INTERFACE_ICONS = ("logo", "composerIcon")
MIN_README_WORDS = 40
SECRET_PATTERNS = ("Bearer ", "client_secret", "api_key=")
SECRET_SCAN_SKIP = {".git", "dist", "assets", "scripts"}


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


class Checker:
    def __init__(self, root):
        self.root = root
        self.failures = []

    def fail(self, message):
        self.failures.append(message)

    def load(self, relative):
        path = self.root / relative
        try:
            with open(path, encoding="utf-8") as handle:
                return json.load(handle)
        except FileNotFoundError:
            self.fail(f"{relative}: missing")
        except (OSError, json.JSONDecodeError) as error:
            self.fail(f"{relative}: cannot parse ({error})")
        return None

    def check_names_and_versions(self):
        versions = {}
        for relative in SHARED_MANIFESTS:
            manifest = self.load(relative)
            if manifest is None:
                continue
            if manifest.get("name") != NAME:
                self.fail(f"{relative}: name is {manifest.get('name')!r}, expected {NAME!r}")
            versions[relative] = manifest.get("version")
        if len(set(versions.values())) > 1:
            listed = ", ".join(f"{path}={version}" for path, version in versions.items())
            self.fail(f"version mismatch across manifests: {listed}")

    def check_openai_package(self):
        manifest = self.load(OPENAI_MANIFEST)
        if manifest is None:
            return
        for problem in openai_package_problems(manifest):
            self.fail(f"{OPENAI_MANIFEST}: {problem}")

    def check_server_map(self, label, config, expected_type, expected_key=NAME, url_field="url"):
        servers = config.get("mcpServers") if isinstance(config, dict) else None
        if not isinstance(servers, dict) or len(servers) != 1:
            count = len(servers) if isinstance(servers, dict) else 0
            self.fail(f"{label}: expected exactly one MCP server, found {count}")
            return
        key, entry = next(iter(servers.items()))
        if key != expected_key:
            self.fail(f"{label}: server is keyed {key!r}, expected {expected_key!r}")
        if not isinstance(entry, dict):
            self.fail(f"{label}: server entry is not an object")
            return
        if entry.get(url_field) != SERVER_URL:
            self.fail(f"{label}: server {url_field} is {entry.get(url_field)!r}, expected {SERVER_URL!r}")
        if expected_type is not None and entry.get("type") != expected_type:
            self.fail(f"{label}: server type is {entry.get('type')!r}, expected {expected_type!r}")

    def check_servers(self):
        for relative, expected_type in (("mcp.json", None), (".mcp.json", "http"), ("gemini-extension.json", "http")):
            config = self.load(relative)
            if config is not None:
                self.check_server_map(relative, config, expected_type)
        config = self.load("mcp_config.json")
        if config is not None:
            self.check_server_map("mcp_config.json", config, None, ANTIGRAVITY_SERVER_KEY, "serverUrl")
            entry = (config.get("mcpServers") or {}).get(ANTIGRAVITY_SERVER_KEY)
            if isinstance(entry, dict) and set(entry) != {"serverUrl"}:
                self.fail("mcp_config.json: the server entry may hold only serverUrl (no type, oauth, headers or variables)")
        zips = sorted((self.root / "dist").glob("*.zip"), key=lambda path: path.stat().st_mtime)
        if zips:
            newest = zips[-1]
            label = f"dist/{newest.name}:mcp.json"
            try:
                with zipfile.ZipFile(newest) as archive:
                    config = json.loads(archive.read("mcp.json"))
            except (KeyError, OSError, zipfile.BadZipFile, json.JSONDecodeError) as error:
                self.fail(f"{label}: cannot read ({error})")
                return
            self.check_server_map(label, config, "streamable-http")

    def check_layout(self):
        if (self.root / "bin").exists():
            self.fail("bin: a top-level bin/ path is not allowed (claude.ai refuses it)")
        if (self.root / "plugin.json").exists():
            self.fail("plugin.json: a root plugin.json is a second Grok manifest; keep it at openai/plugin.json")

    def check_antigravity_logo(self):
        manifest = self.load(ANTIGRAVITY_MANIFEST)
        if manifest is None:
            return
        logo = manifest.get("logo")
        if not isinstance(logo, str) or not logo or not (self.root / logo).is_file():
            self.fail(f"{ANTIGRAVITY_MANIFEST}: logo {logo} does not exist")

    def check_openai_interface(self):
        manifest = self.load("openai/plugin.json")
        if manifest is None:
            return
        interface = manifest.get("extensions", {}).get("com.openai", {}).get("interface")
        if not isinstance(interface, dict):
            self.fail("openai/plugin.json: extensions.com.openai.interface is missing")
            return
        for field, limit in INTERFACE_LIMITS.items():
            value = interface.get(field)
            if not isinstance(value, str) or not value:
                self.fail(f"openai/plugin.json: interface.{field} is missing")
            elif len(value) > limit:
                self.fail(f"openai/plugin.json: interface.{field} has {len(value)} characters, limit {limit}")
        prompts = interface.get("defaultPrompt", [])
        if not isinstance(prompts, list) or len(prompts) > 3:
            self.fail("openai/plugin.json: interface.defaultPrompt must be a list of at most 3 entries")
        else:
            if len(set(prompts)) != len(prompts):
                self.fail("openai/plugin.json: interface.defaultPrompt entries must be unique")
            for prompt in prompts:
                if not isinstance(prompt, str) or len(prompt) > 128:
                    self.fail(f"openai/plugin.json: interface.defaultPrompt entry over 128 characters: {prompt!r}")
        for field in INTERFACE_URLS:
            value = interface.get(field)
            if not isinstance(value, str) or not value.startswith("https://") or len(value) > 1024:
                self.fail(f"openai/plugin.json: interface.{field} must be an https URL of at most 1024 characters")
        for field in INTERFACE_ICONS:
            value = interface.get(field)
            if value and not (self.root / value).is_file():
                self.fail(f"openai/plugin.json: interface.{field} {value} does not exist")

    def check_readme(self):
        path = self.root / "README.md"
        if not path.is_file():
            self.fail("README.md: missing")
            return
        prose = re.sub(r"^```.*?^```", " ", path.read_text(encoding="utf-8"), flags=re.MULTILINE | re.DOTALL)
        words = len(prose.split())
        if words < MIN_README_WORDS:
            self.fail(f"README.md: {words} words outside code fences, need at least {MIN_README_WORDS}")

    def check_secrets(self):
        for path in sorted(self.root.rglob("*")):
            relative = path.relative_to(self.root)
            if not path.is_file() or relative.parts[0] in SECRET_SCAN_SKIP:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for pattern in SECRET_PATTERNS:
                if pattern in text:
                    self.fail(f"{relative}: contains {pattern!r}")

    def run(self):
        self.check_names_and_versions()
        self.check_openai_package()
        self.check_servers()
        self.check_layout()
        self.check_antigravity_logo()
        self.check_openai_interface()
        self.check_readme()
        self.check_secrets()
        return self.failures


def main(argv):
    root = Path(argv[1]).resolve() if len(argv) > 1 else Path(__file__).resolve().parent.parent
    failures = Checker(root).run()
    for failure in failures:
        print(failure)
    if failures:
        return 1
    print("check_manifests: all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
