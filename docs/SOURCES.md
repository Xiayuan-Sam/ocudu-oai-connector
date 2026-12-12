# Source lock and staging

[versions.yaml](../versions.yaml) pins the two upstream snapshots by content digest. Branches with the same name can still differ, and the extracted trees carry no upstream Git metadata, so the digest — not a branch name or a date — is what a build trusts.

## Digest

`src/scripts/prepare.py` walks a snapshot sorted by path and feeds each entry into one SHA-256:

- files: the relative path, then the SHA-256 of the content;
- symlinks: the relative path and the link target (absolute targets and links escaping the snapshot are rejected);
- directories: skipped;
- timestamps and permissions: ignored on purpose, so re-extracting an archive does not invalidate the lock.

The result is a digest of the tree, not of the archive that was downloaded.

## Staging

`make check` computes both digests in a temporary directory and exits without touching `build/`. `make build` then copies each snapshot into `build/<name>-src`, preserving symlinks, and hands those paths to CMake. The snapshot directories themselves are never modified.

Copies are installed only after both snapshots verified, and unchanged files keep their previous timestamps so that Ninja can reuse objects across builds. A digest mismatch aborts the build before anything is staged, which is why a modified input fails with `source hash mismatch` rather than a compiler error.
