import re
from pathlib import Path

_FLAGS = "--listen --disable-comfy-compiler --use-ck-attention --lowvram"


def configure_launcher(install_folder: str, outputs_directory: str) -> str:
    """Add the custom flags to the ComfyUI command in run_nvidia_gpu.bat."""
    launcher = Path(install_folder).absolute() / "run_nvidia_gpu.bat"
    # A trailing backslash would escape the closing quote, and % is special in .bat files
    outputs = outputs_directory.rstrip("\\/").replace("%", "%%")

    # Whatever follows --windows-standalone-build is replaced, so running this
    # again does not duplicate the flags
    content, count = re.subn(
        r"(main\.py --windows-standalone-build).*",
        lambda match: f'{match[1]} {_FLAGS} --output-directory "{outputs}"',
        launcher.read_text(encoding="utf-8"),
    )
    if count != 1:
        raise RuntimeError(f"ComfyUI command not found in {launcher}")
    launcher.write_text(content, encoding="utf-8")
    return str(launcher)
