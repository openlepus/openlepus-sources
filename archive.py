"""Build reproducible, append-only source releases from reviewed inputs."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

REPO = "openlepus/openlepus-sources"
ROOT = Path(__file__).resolve().parent


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fetch(item, target, cache):
    digest = item["sha256"]
    if not re.fullmatch("[a-f0-9]{64}", digest):
        raise ValueError("Invalid input digest")
    if cache and (cache / digest).is_file():
        shutil.copyfile(cache / digest, target)
    else:
        for url in item["urls"]:
            if url.startswith("https://"):
                result = subprocess.run([
                    "curl", "-q", "--proto", "=https", "--proto-redir", "=https",
                    "-fsSL", "--max-time", "240", "--retry", "2", "-o", target, url,
                ])
                if result.returncode:
                    continue
            elif re.fullmatch(r"configs/[a-z0-9.-]+", url):
                shutil.copyfile(ROOT / url, target)
            else:
                raise ValueError("Unsupported source location")
            if sha(target) == digest:
                return
        raise ValueError(f"No verified source for {target.name}")
    if sha(target) != digest:
        raise ValueError(f"Invalid cached source for {target.name}")


def build(tag, entry, directory, cache):
    archive = directory / f"{tag}.tar"
    with tempfile.TemporaryDirectory() as tmp, tarfile.open(
        archive, "w", format=tarfile.USTAR_FORMAT
    ) as tar:
        checks = []
        for name, item in sorted(entry["files"].items()):
            if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_+./-]*", name) or ".." in name:
                raise ValueError(f"Invalid path {name}")
            path = Path(tmp) / Path(name).name
            fetch(item, path, cache)
            header = tarfile.TarInfo(tag + "/" + name)
            header.size = path.stat().st_size
            with path.open("rb") as src:
                tar.addfile(header, src)
            checks.append(f"{sha(path)}  {name}\n")
        data = "".join(checks).encode()
        header = tarfile.TarInfo(tag + "/SHA256SUMS")
        header.size = len(data)
        tar.addfile(header, io.BytesIO(data))
    return archive


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True)


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--cache", type=Path, help="Directory keyed by SHA-256")
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("tags", nargs="*")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    catalog = json.loads((ROOT / "catalog.json").read_text())
    existing = {}
    if args.publish:
        pages = json.loads(gh("api", "--paginate", "--slurp", f"repos/{REPO}/releases?per_page=100"))
        existing = {r["tag_name"]: r for page in pages for r in page}
    for tag in args.tags or sorted(catalog):
        if not re.fullmatch("[a-z0-9][a-z0-9_.+-]*", tag):
            raise ValueError("Invalid version tag")
        entry = catalog[tag]
        expected = entry.get("archive_sha256")
        if tag in existing:
            release = existing[tag]
            assets = {a["name"]: a["digest"] for a in release["assets"]}
            if not expected or release["draft"] or assets != {tag + ".tar": "sha256:" + expected}:
                raise ValueError(f"Release conflict for {tag}. Use a new revision.")
            print(f"Verified existing release {tag}", flush=True)
            continue
        archive = build(tag, entry, args.output, args.cache)
        actual = sha(archive)
        if expected != actual and (expected or args.publish):
            raise ValueError(f"Unexpected archive digest for {tag}: {actual}")
        print(actual, archive.name, flush=True)
        if args.publish:
            target = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
            notes = (f"[Source and build instructions]({entry['source']})\n\n"
                     f"SHA-256 of `{archive.name}` is `{actual}`.\n\n"
                     "Extract the tar file and run `sha256sum -c SHA256SUMS` inside the extracted directory.")
            print(gh("release", "create", tag, str(archive), "-R", REPO, "--target", target,
                     "--title", tag, "--notes", notes, "--latest=false"), flush=True)


if __name__ == "__main__":
    run()
