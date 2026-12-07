#!/usr/bin/env python3
"""Back up the Pulli boards from OpenDesign into design/boards/.

OpenDesign (self-hosted) holds the live design. If it fails or loses data, design/boards/
is what we import again. Run this after every design change made in OpenDesign, then commit.

It uses OpenDesign's own export (GET /api/projects/<id>/archive?root=Pulli-App-Design, the project zip
limited to the boards folder), unpacks the *.dc.html boards, canvas.json, support.js and Canvas.html
into design/boards/, removes local board files that no longer exist in OpenDesign, and saves the project's
custom instructions and metadata to design/boards/_opendesign/.

Usage (repo root):
    python3 scripts/backup-opendesign.py            download and write the backup
    python3 scripts/backup-opendesign.py --check    report differences only, write nothing

The server's address is private: it comes from OPENDESIGN_URL or, if that is not set, from the first
line of .opendesign-url in the repo root (a local file that is never committed). OPENDESIGN_PROJECT
overrides the project id.
"""
import io
import json
import os
import subprocess
import sys
import urllib.parse
import zipfile
from pathlib import Path

def _base_url() -> str:
    url = os.environ.get("OPENDESIGN_URL", "").strip()
    local = Path(__file__).resolve().parent.parent / ".opendesign-url"
    if not url and local.exists():
        text = local.read_text().strip()
        url = text.splitlines()[0].strip() if text else ""
    if not url:
        sys.exit("Set OPENDESIGN_URL (or put the address in .opendesign-url) to reach OpenDesign.")
    return url.rstrip("/")


BASE = _base_url()
PROJECT = os.environ.get("OPENDESIGN_PROJECT", "f82970a7-5ae5-4586-8206-4c120ca88703")
FOLDER = "Pulli-App-Design/"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "design" / "boards"
META = OUT / "_opendesign"
# Files the export generates itself; the design rules live in OpenDesign's design-notes/, so they are left out.
GENERATED = {"DESIGN-HANDOFF.md", "DESIGN-MANIFEST.json"}


def get(path: str) -> bytes:
    # curl rather than urllib: urllib cut long responses short through some proxies.
    url = f"{BASE}/api/projects/{PROJECT}{path}"
    return subprocess.run(["curl", "-sSf", "--retry", "3", "--max-time", "120", url],
                          check=True, capture_output=True).stdout


def main() -> int:
    check = "--check" in sys.argv[1:]
    # OpenDesign's own export: the project archive, limited to the boards folder.
    blob = get("/archive?root=" + urllib.parse.quote(FOLDER.rstrip("/")))
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        remote = {n: z.read(n) for n in z.namelist()
                  if not n.endswith("/") and n not in GENERATED}
    if not any(n.endswith(".dc.html") for n in remote) or "canvas.json" not in remote:
        print(f"The export of {FOLDER} has no boards or canvas.json; refusing to touch the backup.")
        return 1

    changed = []
    for rel, data in sorted(remote.items()):
        dest = OUT / rel
        if not dest.exists() or dest.read_bytes() != data:
            changed.append(rel)
            if not check:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(data)

    stale = sorted(p.relative_to(OUT).as_posix() for p in OUT.rglob("*")
                   if p.is_file() and not p.relative_to(OUT).as_posix().startswith("_opendesign/")
                   and p.relative_to(OUT).as_posix() not in remote)
    if not check:
        for rel in stale:
            (OUT / rel).unlink()
        project = json.loads(get(""))["project"]
        META.mkdir(parents=True, exist_ok=True)
        (META / "custom-instructions.txt").write_text(project.get("customInstructions") or "")
        keep = {k: project.get(k) for k in ("id", "name", "metadata")}
        (META / "project.json").write_text(json.dumps(keep, indent=2, ensure_ascii=False) + "\n")

    verb = "differ" if check else "updated"
    print(f"{len(remote)} files in the OpenDesign export, {len(changed)} {verb}, {len(stale)} "
          f"{'would be removed' if check else 'removed'}.")
    for rel in changed:
        print(f"  ~ {rel}")
    for rel in stale:
        print(f"  - {rel}")
    return 1 if check and (changed or stale) else 0


if __name__ == "__main__":
    sys.exit(main())
