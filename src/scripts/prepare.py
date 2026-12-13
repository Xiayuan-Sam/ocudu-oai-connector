#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-3-Clause-Open-MPI
"""Verify the upstream snapshots and stage disposable build sources."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

import yaml

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "build"


def digest(tree):
    """Hash paths, file contents and symlink targets, independent of archive timestamps."""
    h = hashlib.sha256()
    for path in sorted(tree.rglob("*")):
        if path.is_symlink():
            if path.readlink().is_absolute() or not path.resolve().is_relative_to(tree.resolve()):
                raise ValueError(f"link outside snapshot: {path}")
            data = b"L" + os.fsencode(os.readlink(path))
        elif path.is_file():
            data = b"F" + path.read_bytes()
        elif path.is_dir():
            continue
        else:
            raise ValueError(f"unexpected file: {path}")
        h.update(os.fsencode(path.relative_to(tree)) + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()


def patches_for(name):
    """Return sorted patch files for an upstream tree (ocudu or oai)."""
    folder = ROOT / "src/patch" / name
    return sorted(folder.glob("*.patch")) if folder.is_dir() else []


def apply_patches(name, tree, dry_run=False):
    """Apply all patches for `name` onto `tree` (or dry-run against the read-only snapshot)."""
    for patch_file in patches_for(name):
        cmd = ["patch", "--batch", "--forward", "--no-backup-if-mismatch",
               "-r", os.devnull, "-p1", "-d", str(tree), "-i", str(patch_file)]
        if dry_run:
            cmd.append("--dry-run")
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            detail = (proc.stderr or proc.stdout).strip()
            raise ValueError(f"{name}: failed to apply patch {patch_file.name}: {detail}")
        verb = "checked" if dry_run else "applied"
        print(f"{name}: {verb} {patch_file.name}", flush=True)


def assemble(name, entry, dest=None):
    source = ROOT / entry["path"]
    if not source.is_dir() or not source.resolve().is_relative_to((ROOT / ("repo_" + name)).resolve()):
        raise ValueError(f"missing or invalid snapshot: {source}")
    actual = digest(source)
    if actual != entry["sha256"]:
        raise ValueError(f"{name}: source hash mismatch ({actual}). Review the upstream changes before updating versions.yaml.")
    if dest is not None:
        shutil.copytree(source, dest, symlinks=True)
        apply_patches(name, dest, dry_run=False)
    else:
        apply_patches(name, source, dry_run=True)
    print(f"{name}: {actual[:12]} verified", flush=True)


def install(staged, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.is_symlink():
        raise ValueError(f"unexpected symlink: {target}")
    if target.exists():
        # Preserve timestamps on identical files so Ninja reuses its objects.
        for path in staged.rglob("*"):
            old = target / path.relative_to(staged)
            if path.is_symlink() or not path.is_file():
                continue
            if (not old.is_symlink() and old.is_file()
                    and path.stat().st_size == old.stat().st_size
                    and path.read_bytes() == old.read_bytes()):
                old_stat = old.stat()
                os.utime(path, ns=(old_stat.st_atime_ns, old_stat.st_mtime_ns))
            else:
                path.touch()
        target.rename(staged.with_name(staged.name + ".old"))
    staged.rename(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the snapshot digests only")
    args = parser.parse_args()
    entries = yaml.safe_load((ROOT / "versions.yaml").read_text())["upstream"]
    if BUILD.is_symlink():
        raise ValueError("build must be a local directory")
    if args.check:
        for name in ("ocudu", "oai"):
            assemble(name, entries[name])
        return
    BUILD.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        stage = Path(tmp).resolve()
        for name in ("ocudu", "oai"):
            assemble(name, entries[name], stage / name)
        (BUILD / "profile").write_text("prepared\n")
        for name in ("ocudu", "oai"):
            install(stage / name, BUILD / (name + "-src"))


if __name__ == "__main__":
    main()
