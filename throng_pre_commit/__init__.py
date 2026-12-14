"""pre-commit hook for throng: downloads the pinned throng release once, checks its
SHA-256, caches it, and runs it with the hook's arguments."""

import hashlib
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile
from pathlib import Path

THRONG_VERSION = "0.5.0"
REPO = "Mattbusel/throng"


def _asset() -> str:
    system = platform.system()
    machine = platform.machine().lower()
    arm = machine in ("arm64", "aarch64")
    x64 = machine in ("x86_64", "amd64")
    if system == "Linux" and x64:
        return "throng-x86_64-unknown-linux-musl.tar.gz"
    if system == "Linux" and arm:
        return "throng-aarch64-unknown-linux-musl.tar.gz"
    if system == "Darwin" and arm:
        return "throng-aarch64-apple-darwin.tar.gz"
    if system == "Windows" and x64:
        return "throng-x86_64-pc-windows-msvc.zip"
    if system == "Windows" and arm:
        return "throng-aarch64-pc-windows-msvc.zip"
    raise SystemExit(
        f"throng-pre-commit: no prebuilt throng for {system}/{machine}; "
        "install it with `cargo install throng` and set THRONG_BIN to its path"
    )


def _cache_dir() -> Path:
    base = os.environ.get("THRONG_PRE_COMMIT_CACHE")
    if base:
        return Path(base)
    if platform.system() == "Windows":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    else:
        root = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache"))
    return root / "pre-commit-throng"


def _fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "throng-pre-commit"})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return resp.read()


def ensure_binary() -> Path:
    override = os.environ.get("THRONG_BIN")
    if override:
        return Path(override)
    exe = "throng.exe" if platform.system() == "Windows" else "throng"
    target = _cache_dir() / THRONG_VERSION / exe
    if target.is_file():
        return target
    asset = _asset()
    base = f"https://github.com/{REPO}/releases/download/v{THRONG_VERSION}/{asset}"
    print(f"throng-pre-commit: downloading {asset} (v{THRONG_VERSION})", file=sys.stderr)
    data = _fetch(base)
    expected = _fetch(base + ".sha256").decode().split()[0].strip().lower()
    actual = hashlib.sha256(data).hexdigest()
    if expected != actual:
        raise SystemExit(f"throng-pre-commit: checksum mismatch for {asset}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        archive = Path(tmp) / asset
        archive.write_bytes(data)
        if asset.endswith(".zip"):
            with zipfile.ZipFile(archive) as z:
                z.extractall(tmp)
        else:
            with tarfile.open(archive) as t:
                t.extractall(tmp, filter="data") if hasattr(tarfile, "data_filter") else t.extractall(tmp)
        found = next((p for p in Path(tmp).rglob(exe) if p.is_file()), None)
        if found is None:
            raise SystemExit(f"throng-pre-commit: {asset} has no {exe}")
        staged = Path(tmp) / (exe + ".new")
        shutil.copy2(found, staged)
        staged.chmod(0o755)
        os.replace(staged, target)
    return target


def main() -> int:
    binary = ensure_binary()
    args = sys.argv[1:] or ["check"]
    return subprocess.call([str(binary), *args])


if __name__ == "__main__":
    raise SystemExit(main())
