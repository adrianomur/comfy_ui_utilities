import re
from pathlib import Path

# Not a model folder. Pointing it at the models folder would make ComfyUI load,
# and ComfyUI-Manager install, custom nodes from there.
_KEEP_COMMENTED = "custom_nodes:"


def create_model_paths(install_folder: str, models_folder: str) -> str:
    """
    Create ComfyUI/extra_model_paths.yaml from the example shipped with ComfyUI,
    with the comfyui section enabled and pointing at models_folder.
    """
    comfyui = Path(install_folder).absolute() / "ComfyUI"
    # The example is copied, not renamed: it is tracked by git in the ComfyUI repo
    example = (comfyui / "extra_model_paths.yaml.example").read_text(encoding="utf-8")

    header, found, rest = example.partition("#comfyui:\n")
    if not found:
        raise RuntimeError("comfyui section not found in extra_model_paths.yaml.example")
    section, separator, footer = rest.partition("\n\n")

    lines = [_enable_line(line, models_folder) for line in section.splitlines()]
    if not any(line.startswith("     base_path:") for line in lines):
        raise RuntimeError("base_path not found in extra_model_paths.yaml.example")

    target = comfyui / "extra_model_paths.yaml"
    target.write_text(
        header + "comfyui:\n" + "\n".join(lines) + separator + footer, encoding="utf-8")
    return str(target)


def _enable_line(line: str, models_folder: str) -> str:
    content = line.removeprefix("#")
    text = content.strip()
    if text.startswith(_KEEP_COMMENTED):
        return line
    if text.startswith("base_path:"):
        quoted = models_folder.replace("'", "''")
        return f"     base_path: '{quoted}'"
    if text == "#is_default: true":
        return content.replace("#", "", 1)
    # base_path is the models folder itself, so "models/loras/" becomes "loras/"
    return re.sub(r"^(\s+(?:\w+: )?)models/", r"\1", content)
