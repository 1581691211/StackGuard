"""Repository reproducibility, link integrity, and license/data hygiene verifier."""

from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DOCS_TO_CHECK = [
    ROOT / "README.md",
    ROOT / "SUBMISSION_README.md",
    ROOT / "HANDOFF.md",
    ROOT / "docs" / "VIDEO_SCRIPT_3MIN.md",
]
LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
LICENSE_ID_RE = re.compile(r"(?:License\s*(?:Number|ID)\s*[:=#]\s*)\d{5,}", re.IGNORECASE)


def check_markdown_links():
    broken = []
    for doc in DOCS_TO_CHECK:
        if not doc.exists():
            broken.append(f"Missing doc: {doc.relative_to(ROOT)}")
            continue
        text = doc.read_text(encoding="utf-8")
        for raw_target in LINK_RE.findall(text):
            target = raw_target.strip().split()[0]
            if target.startswith(("http://", "https://", "mailto:", "file://", "#")):
                continue
            path_part = target.split("#", 1)[0]
            if not path_part:
                continue
            resolved = (doc.parent / path_part).resolve()
            if not resolved.exists():
                broken.append(f"{doc.relative_to(ROOT)} -> {raw_target}")
    return broken


def check_data_and_license_hygiene():
    issues = []
    for p in ROOT.rglob("*"):
        if ".git" in p.parts or p.is_dir():
            continue
        name_low = p.name.lower()
        if "bed-bpp_v1.json" in name_low or (p.suffix.lower() == ".json" and p.stat().st_size > 20 * 1024 * 1024):
            issues.append(f"Prohibited raw large dataset file in repo: {p.relative_to(ROOT)}")
        if p.suffix.lower() in {".md", ".txt", ".json", ".py", ".m", ".csv"} and p.stat().st_size < 5 * 1024 * 1024:
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if LICENSE_ID_RE.search(content):
                issues.append(f"Potential unredacted MATLAB license ID in: {p.relative_to(ROOT)}")
    return issues


def main():
    broken = check_markdown_links()
    hygiene = check_data_and_license_hygiene()
    print(f"[verify_reproducibility] Docs checked: {len(DOCS_TO_CHECK)} | Broken relative links: {len(broken)}")
    for b in broken:
        print(f"  BROKEN LINK: {b}")
    print(f"[verify_reproducibility] Data/license hygiene issues: {len(hygiene)}")
    for h in hygiene:
        print(f"  HYGIENE ISSUE: {h}")
    if broken or hygiene:
        sys.exit(1)
    print("[verify_reproducibility] PASS")


if __name__ == "__main__":
    main()
