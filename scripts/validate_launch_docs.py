"""Validate Phase 16 documentation and issue forms; read-only, no network."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
from urllib.parse import unquote, urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]
errors = []
paths = list((ROOT / "docs/launch").glob("*.md"))
paths += list((ROOT / "docs/guides").glob("*.md"))
paths += [ROOT / p for p in ("CONTRIBUTING.md", "SECURITY.md", "SUPPORT.md", "CODE_OF_CONDUCT.md", "CHANGELOG.md")]
for path in paths:
    if not path.is_file():
        errors.append(f"Missing {path.relative_to(ROOT)}")
        continue
    content = path.read_text(encoding="utf-8")
    # Simple Markdown links and HTML image paths in these controlled documents.
    content = re.sub(r"```[\s\S]*?```", "", content)
    targets = re.findall(r"\]\(([^)\s]+)\)", content)
    targets += re.findall(r'\bsrc="([^"]+)"', content)
    for target in targets:
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or not parsed.path:
            continue
        resolved = (path.parent / unquote(parsed.path)).resolve()
        if not resolved.is_relative_to(ROOT) or not resolved.exists():
            errors.append(f"{path.relative_to(ROOT)}: missing or unsafe link {target}")

forms = ROOT / ".github/ISSUE_TEMPLATE"
expected = {"bug-report.yml", "compatibility-report.yml", "game-suggestion.yml",
            "metadata-correction.yml", "feature-request.yml", "translation-report.yml",
            "documentation-issue.yml", "private-contact.yml"}
for name in sorted(expected | {"config.yml"}):
    path = forms / name
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("expected mapping")
        if name == "config.yml":
            if data.get("blank_issues_enabled") is not False:
                raise ValueError("blank issues should be disabled")
            continue
        if not all(data.get(k) for k in ("name", "description", "body")):
            raise ValueError("missing required form key")
        ids = set()
        for field in data["body"]:
            if field["type"] == "markdown":
                continue
            key = field["id"]
            if key in ids or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
                raise ValueError(f"invalid or duplicate field ID {key}")
            ids.add(key)
            if field["type"] not in {"input", "textarea", "dropdown", "checkboxes"}:
                raise ValueError(f"unsupported type for {key}")
            if not field["attributes"].get("label"):
                raise ValueError(f"missing label for {key}")
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as exc:
        errors.append(f"{name}: {exc}")

try:
    root = ET.parse(ROOT / "docs/launch/header.svg").getroot()
    if root.tag != "{http://www.w3.org/2000/svg}svg":
        errors.append("Invalid SVG root")
except (OSError, ET.ParseError) as exc:
    errors.append(f"SVG: {exc}")

if errors:
    print("\n".join(errors), file=sys.stderr)
    sys.exit(1)
print(f"Launch documentation: {len(paths)} documents, {len(expected)} forms and SVG checked.")
print("External URLs, GitHub rendering, binaries and release gates require separate verification.")
