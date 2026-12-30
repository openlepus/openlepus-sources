# OpenLepus sources

[简体中文](README_zh_CN.md)

Download the corresponding third-party sources for [OpenLepus](https://github.com/openlepus/openlepus) firmware from [Releases](https://github.com/openlepus/openlepus-sources/releases). Use the direct links and SHA-256 digests in the firmware manifest. Select the named **.tar asset** for each dependency. GitHub’s automatic repository snapshots contain the catalog and archiver only.

Each version is shared across firmware releases. Extract the tar and run `sha256sum -c SHA256SUMS` inside its directory. Upstream files retain their own licenses.

- **Linux for BPI-R3** includes the upstream base, stable patch, exact kernel configuration and OpenLepus build inputs. Extract the base, then run `xz -dc patch-6.18.67.xz | patch --batch --fuzz=0 -p1 -d linux-6.18` for version 6.18.67. See the [matched build recipe](https://github.com/openlepus/openlepus/blob/5c7bf4e9/tools/build.mbtx#L302-L361) for the compiler settings and board target.
- **Alpine** archives use the source package name and revision. Each includes the APKBUILD and its local patches and downloads. Use Alpine’s aarch64 build environment and `abuild`. The ncurses recipe supplies libncursesw.

## Adding a dependency version

Use Python 3.11 or newer, curl, Git and the GitHub CLI. Add an entry to [catalog.json](catalog.json) using the existing format. Pin every input to a reviewed SHA-256 digest. List one or more HTTPS mirrors or a local file under configs. Record the recipe URL. Keep older versions available.

Run `python3 archive.py TAG` to build into dist. Check the contents and set archive_sha256 to the printed digest. Run the same command again to verify it. For offline verification, use `--cache DIRECTORY` with files named by SHA-256.

On main, [the workflow](.github/workflows/archive.yml) checks existing release digests and publishes missing versions. It refuses conflicting releases and never replaces an attachment. Use a new revision if inputs change. To resume after a transient failure, run the workflow again.
