# Releasing

A release is a version tag plus the Linux AppImage and the macOS zip. A ROM is not stored in Git, not uploaded as an Actions artifact, and not attached to the release.

## Version

1. Set `VERSION` to the new version, for example `0.1.1`.
2. Add a `## 0.1.1` section to `CHANGELOG.md`.
3. The tag is `v` plus that version: `v0.1.1`.

## Linux release

```sh
./build-docker.sh
```

That command packs the Linux player kit in Docker.

## macOS release

```sh
./build-macos.sh
```

That command packs the macOS player kit on a Mac.

GitHub workflows `linux.yml` and `macos.yml` build the same kits. `release.yml` publishes after both succeed.
