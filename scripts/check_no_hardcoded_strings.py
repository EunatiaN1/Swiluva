#!/usr/bin/env python3
"""
Swiluva Localisation Lint Rule:
Rejects hardcoded user-facing JSX text nodes in mobile/src and web-admin/src.
All user-facing text must be resolved via t("string_id") from the Translation table.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCAN_DIRS = [ROOT / "mobile" / "src", ROOT / "web-admin" / "src"]

# Matches JSX text between > and < that contains at least 2 alphabetic letters
# and is not an expression { ... } or pure symbols/numbers/emoji.
JSX_TEXT_RE = re.compile(r">\s*([^<{}>]*[A-Za-z]{2,}[^<{}>]*)\s*<")

# Allowlist for non-user-facing technical tokens (e.g. HTML entities or brand-only icons)
ALLOWED_LITERALS = {"CSV", "pH", "NPK", "mm", "ha", "%", "kg", "24h", "48h", "72h", "SPI"}


def scan_file(path: Path) -> list[tuple[int, str]]:
    violations = []
    content = path.read_text(encoding="utf-8")
    for line_no, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("//") or stripped.startswith("/*") or stripped.startswith("*"):
            continue
        for match in JSX_TEXT_RE.finditer(line):
            text = match.group(1).strip()
            if not text or text in ALLOWED_LITERALS:
                continue
            # Ignore TypeScript generics like Promise<Response> or Array<string>
            if re.match(r"^[A-Za-z0-9_.,\s\[\]|]+$", text) and ("(" in line or ":" in line or "interface " in line or "type " in line):
                continue
            violations.append((line_no, text))
    return violations


def main() -> int:
    total = 0
    for scan_dir in SCAN_DIRS:
        if not scan_dir.exists():
            continue
        for tsx in sorted(scan_dir.rglob("*.tsx")):
            hits = scan_file(tsx)
            for line_no, text in hits:
                print(f"LINT ERROR: Hardcoded user-facing string in {tsx.relative_to(ROOT)}:{line_no}: {text!r}")
                total += 1
    if total > 0:
        print(f"\nFailed: {total} hardcoded user-facing string(s) found. Use t('string_id') instead.")
        return 1
    print("PASS: Zero hardcoded user-facing strings found in mobile/src and web-admin/src.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
