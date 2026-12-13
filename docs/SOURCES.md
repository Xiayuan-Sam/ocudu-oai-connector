# Source lock and staging

[versions.yaml](../versions.yaml) pins the two upstream snapshots by content digest. Branches with the same name can still differ, and the extracted trees carry no upstream Git metadata, so the digest — not a branch name or a date — is what a build trusts.

## Digest

`src/scripts/prepare.py` walks a snapshot sorted by path and feeds each entry into one SHA-256:

- files: the relative path, then the SHA-256 of the content;
- symlinks: the relative path and the link target (absolute targets and links escaping the snapshot are rejected);
- directories: skipped;
- timestamps and permissions: ignored on purpose, so re-extracting an archive does not invalidate the lock.

The result is a digest of the tree, not of the archive that was downloaded.

## Provenance

`versions.yaml` also records the repository, the branch, the commit and the commit date of each
snapshot. They are informational: only the digest decides whether a build may proceed.

| Snapshot | Repository | Branch | Commit | Committed |
|---|---|---|---|---|
| OCUDU | `ocudu/ocudu` | `main` | `0ad4b6c0ac13e4b22961679d1aa7519a8b41882e` | 2026-12-10 18:32:17 +0100 |
| OAI | `OPENAIRINTERFACE/openairinterface5g` | `develop` | `35b6462438ef5856e5fd6b54c90c81885b1aa4f9` | 2026-12-08 14:08:52 +0100 |

Both links were confirmed by content, not by name: fetching the commit, exporting its tree and
running the digest above over the export yields exactly the pinned digest of the snapshot. That
is why a re-extracted archive of the same commit passes `make check` while a newer commit of the
same branch does not.

## Staging

`make check` verifies both snapshot paths and digests in place, and dry-runs any patches under `src/patch/<name>/*.patch`, without touching `build/`. `make build` then copies each snapshot into `build/<name>-src`, preserving symlinks, applies the patches from `src/patch/<name>/` to those disposable copies, and hands those paths to CMake. The snapshot directories themselves are never modified.

Copies are installed only after both snapshots verified, and unchanged files keep their previous timestamps so that Ninja can reuse objects across builds. A digest mismatch aborts the build before anything is staged, which is why a modified input fails with `source hash mismatch` rather than a compiler error.
