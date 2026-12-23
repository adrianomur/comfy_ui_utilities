import os
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

import click
import requests
from tqdm import tqdm

_CHUNK_SIZE = 1024 * 1024  # 1MB


def _download_archive(url: str, archive_path: Path) -> None:
    """Download url to archive_path, skipping it if already fully downloaded."""
    with requests.get(url, stream=True, timeout=60) as r:
        r.raise_for_status()
        total_size = int(r.headers.get("content-length", 0))
        if total_size and archive_path.exists() and archive_path.stat().st_size == total_size:
            click.echo(f"Already downloaded: {archive_path}")
            return

        temp_path = archive_path.with_name(f"_incomplete_{archive_path.name}")
        with open(temp_path, "wb") as f, tqdm(
            total=total_size or None, unit="B", unit_scale=True, desc=archive_path.name
        ) as progress:
            for chunk in r.iter_content(chunk_size=_CHUNK_SIZE):
                f.write(chunk)
                progress.update(len(chunk))

    if total_size and temp_path.stat().st_size != total_size:
        raise RuntimeError(f"Incomplete download of {url}, please run the command again")
    os.replace(temp_path, archive_path)


def _extract_archive(archive_path: Path, destination: Path) -> None:
    """Extract a .7z archive with 7-Zip, or with the tar.exe bundled in Windows."""
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    seven_zip = shutil.which("7z") or os.path.join(program_files, "7-Zip", "7z.exe")
    # Full path: a "tar" found on PATH may be GNU tar, which cannot read .7z
    windows_tar = os.path.join(
        os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tar.exe")

    if os.path.isfile(seven_zip):
        command = [seven_zip, "x", str(archive_path), f"-o{destination}", "-y"]
    elif os.path.isfile(windows_tar):
        command = [windows_tar, "-xf", str(archive_path), "-C", str(destination)]
    else:
        raise RuntimeError("7-Zip not found, install it from https://www.7-zip.org")

    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            f"Extraction failed. If it fails again, delete {archive_path} and retry") from e


def _find_portable_root(extracted: Path) -> Path:
    """The archive wraps everything in a single folder: return the one with ComfyUI in it."""
    for candidate in (extracted, *extracted.iterdir()):
        if (candidate / "ComfyUI").is_dir() and (candidate / "python_embeded").is_dir():
            return candidate
    raise RuntimeError(f"The archive is not a ComfyUI portable build, see {extracted}")


def setup_comfyui(portable_url: str | None, install_folder: str | None) -> str:
    """
    Download the ComfyUI portable archive and extract it so that install_folder
    directly contains ComfyUI/ and python_embeded/.
    Never touches an existing install: install_folder must be missing or empty.
    """
    if not portable_url:
        raise ValueError("The ComfyUI portable URL is not set in config.json")
    if not install_folder:
        raise ValueError("The ComfyUI install folder is not set in config.json")

    target = Path(install_folder).absolute()
    if target.exists() and (not target.is_dir() or any(target.iterdir())):
        raise FileExistsError(
            f"{target} already exists and is not empty. Rename or remove it first.")

    # Work next to the target, so the final move is a rename on the same drive
    # and a failed run never leaves a half-extracted install behind.
    staging = target.with_name(f"{target.name}_setup")
    extracted = staging / "extracted"
    if extracted.exists():
        shutil.rmtree(extracted)
    extracted.mkdir(parents=True)

    archive_path = staging / (os.path.basename(urlparse(portable_url).path) or "comfyui.7z")
    _download_archive(portable_url, archive_path)

    click.echo(f"Extracting {archive_path.name}...")
    _extract_archive(archive_path, extracted)

    portable_root = _find_portable_root(extracted)
    if target.exists():
        target.rmdir()  # empty, checked above
    portable_root.rename(target)
    shutil.rmtree(staging)
    return str(target)
