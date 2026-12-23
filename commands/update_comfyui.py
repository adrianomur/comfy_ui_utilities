import re
import subprocess
import tempfile
from pathlib import Path

import click

from commands.custom_nodes import update_custom_nodes

_TORCH_PACKAGES = ["torch", "torchvision", "torchaudio"]
_PRINT_VERSIONS = (
    "import sys; from importlib.metadata import version; "
    "[print(f'{name}=={version(name)}') for name in sys.argv[1:]]"
)


def update_comfyui(install_folder: str | None, repositories: list[str]) -> None:
    """
    Update a ComfyUI portable install to the latest stable release, install or
    update the custom nodes in repositories, then upgrade PyTorch and all the
    Python dependencies.
    """
    if not install_folder:
        raise ValueError("The ComfyUI install folder is not set in config.json")

    root = Path(install_folder).absolute()
    update_folder = root / "update"
    stable_script = update_folder / "update_comfyui_stable.bat"
    dependencies_script = update_folder / "update_comfyui_and_python_dependencies.bat"
    for script in (stable_script, dependencies_script):
        if not script.is_file():
            raise FileNotFoundError(f"Update script not found: {script}")

    # Code first, so that the dependencies match the updated requirements.txt
    click.echo("Updating ComfyUI to the latest stable release...")
    _run(["cmd", "/c", str(stable_script), "nopause"], cwd=update_folder)

    requirements = [
        root / "ComfyUI" / "requirements.txt",
        *update_custom_nodes(root / "ComfyUI", repositories),
    ]

    # dependencies_script is not run directly: it would also switch ComfyUI from
    # the stable release to the development version. Only its PyTorch index is
    # used, because it depends on the CUDA version of the portable build.
    index = re.search(r"https://download\.pytorch\.org/whl/\w+", dependencies_script.read_text())
    if not index:
        raise RuntimeError(f"PyTorch index URL not found in {dependencies_script}")

    python = str(root / "python_embeded" / "python.exe")
    pip_upgrade = [python, "-s", "-m", "pip", "install", "--upgrade"]

    # PyPI can have a newer, CPU-only PyTorch that pip would prefer over the CUDA
    # build. So take PyTorch from its own index only, then pin it for the rest.
    click.echo("Updating PyTorch...")
    _run([*pip_upgrade, *_TORCH_PACKAGES, "--index-url", index.group()], cwd=update_folder)

    click.echo("Updating Python dependencies...")
    installed = subprocess.run(
        [python, "-s", "-c", _PRINT_VERSIONS, *_TORCH_PACKAGES],
        check=True, capture_output=True, text=True,
    ).stdout
    # One call for ComfyUI and the custom nodes, so pip finds versions that suit all
    requirement_args = [arg for path in requirements for arg in ("-r", str(path))]
    with tempfile.TemporaryDirectory() as temp_folder:
        constraints = Path(temp_folder) / "constraints.txt"
        constraints.write_text(installed)
        _run(
            [
                *pip_upgrade, *requirement_args, "pygit2",
                "--extra-index-url", index.group(), "-c", str(constraints),
            ],
            cwd=update_folder,
        )

    _run(
        [python, "-s", "-c",
         "import sys, torch; sys.exit(None if torch.version.cuda else 'PyTorch has no CUDA support')"],
        cwd=update_folder,
    )


def _run(command: list[str], cwd: Path) -> None:
    try:
        subprocess.run(command, cwd=cwd, check=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Update failed with exit code {e.returncode}, see the output above") from e
