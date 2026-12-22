"""Resolve the pinned Hugo Extended release without a system installation."""

import hashlib
import platform
import shutil
import tarfile
import tempfile
import zipfile
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

VERSION = "0.172.4"
# Release suffix, executable, archive SHA-256, extracted executable SHA-256.
RELEASES = {
    "Windows": (
        "windows-amd64.zip", "hugo.exe",
        "6f4c8a341bad6dde90ecd449d2e1af2a9e4f04ec5f1eb2e991b340d5052414fe",
        "1dab1462c02e659afe6a9a202e1baf8ca45eebf395172b1d4aa94be362446b04",
    ),
    "Linux": (
        "linux-amd64.tar.gz", "hugo",
        "e7a5c3373338eea0dad89f13a612ea2885cf60b25d72f33ce772f4a6f9a82a14",
        "7495cb5d5c260cf2d5e85037438011fa8494090ee943063cbadaa634666ffad6",
    ),
}


def _verified(path: Path, digest: str) -> bool:
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == digest


def hugo(root: Path) -> Path:
    system = platform.system()
    if system not in RELEASES or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise RuntimeError("Hugo Extended requires Windows or Linux on amd64")
    suffix, name, archive_hash, binary_hash = RELEASES[system]
    cache = root.resolve() / ".cache" / "blog-hugo"
    cache.mkdir(parents=True, exist_ok=True)
    binary = cache / name
    if _verified(binary, binary_hash) and (system == "Windows" or binary.stat().st_mode & 0o100):
        return binary

    archive = cache / f"hugo_extended_{VERSION}_{suffix}"
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        if not _verified(archive, archive_hash):
            url = f"https://github.com/gohugoio/hugo/releases/download/v{VERSION}/{archive.name}"
            download = Path(tmp) / archive.name
            try:
                with urlopen(url, timeout=60) as response, download.open("wb") as out:
                    shutil.copyfileobj(response, out)
            except HTTPException as exc:
                raise RuntimeError(f"Failed to download {archive.name}: {exc}") from exc
            if not _verified(download, archive_hash):
                raise RuntimeError(f"SHA-256 mismatch: {archive.name}")
            download.replace(archive)

        target = Path(tmp) / name
        with target.open("wb") as out:
            if system == "Windows":
                with zipfile.ZipFile(archive) as package, package.open(name) as src:
                    shutil.copyfileobj(src, out)
            else:
                with tarfile.open(archive, "r:gz") as package, package.extractfile(name) as src:
                    shutil.copyfileobj(src, out)
        if not _verified(target, binary_hash):
            raise RuntimeError(f"SHA-256 mismatch: {name}")
        target.chmod(0o755)
        target.replace(binary)
    return binary
