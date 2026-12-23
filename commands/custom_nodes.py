import subprocess
from pathlib import Path

import click


def update_custom_nodes(comfyui_folder: Path, repositories: list[str]) -> list[Path]:
    """
    Clone each repository into ComfyUI/custom_nodes, or pull it if already there.
    Returns the requirements.txt files of all the enabled custom nodes, including
    those not in repositories, still to be installed.
    """
    custom_nodes = comfyui_folder / "custom_nodes"
    for url in repositories:
        name = url.rstrip("/").split("/")[-1].removesuffix(".git")
        folder = custom_nodes / name
        if not folder.exists():
            click.echo(f"Installing {name}...")
            command = ["git", "clone", url, str(folder)]
        elif (folder / ".git").exists():
            click.echo(f"Updating {name}...")
            command = ["git", "-C", str(folder), "pull", "--ff-only"]
        else:
            # Without this check git would pull the ComfyUI repo that contains it
            raise RuntimeError(f"{folder} exists but is not a git repository")

        try:
            subprocess.run(command, check=True)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"git failed for {name}, see the output above") from e

    # ComfyUI does not load the folders ending in .disabled
    return sorted(
        path for path in custom_nodes.glob("*/requirements.txt")
        if not path.parent.name.endswith(".disabled")
    )
