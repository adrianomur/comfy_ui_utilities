import click

from commands.launcher import configure_launcher
from commands.model_paths import create_model_paths
from commands.setup_comfyui import setup_comfyui
from commands.update_comfyui import update_comfyui
from config import load_config


@click.group()
def cli() -> None:
    """ComfyUI utilities."""


@cli.command("setup")
def cmd_setup() -> None:
    """Install, update and configure a fresh ComfyUI portable."""
    general = load_config().get("general", {})
    install_folder = general.get("comfyui_install_folder")
    models_folder = general.get("models_folder")
    if not models_folder:
        raise click.ClickException("The models folder is not set in config.json")
    outputs_directory = general.get("outputs_directory")
    if not outputs_directory:
        raise click.ClickException("The outputs directory is not set in config.json")
    try:
        path = setup_comfyui(
            portable_url=general.get("comfyui_portable_url"),
            install_folder=install_folder,
        )
        click.echo(f"ComfyUI installed in: {path}")
        update_comfyui(install_folder)
        model_paths = create_model_paths(install_folder, models_folder)
        click.echo(f"Model paths set in: {model_paths}")
        launcher = configure_launcher(install_folder, outputs_directory)
        click.echo(f"Launch flags set in: {launcher}")
    except (OSError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from e
    click.echo("ComfyUI is ready.")


@cli.command("update")
def cmd_update() -> None:
    """Update ComfyUI, PyTorch and the Python dependencies."""
    general = load_config().get("general", {})
    try:
        update_comfyui(general.get("comfyui_install_folder"))
    except (OSError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from e
    click.echo("ComfyUI is up to date.")


if __name__ == "__main__":
    cli()
