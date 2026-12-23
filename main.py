import click

from commands.setup_comfyui import setup_comfyui
from config import load_config


@click.group()
def cli() -> None:
    """ComfyUI utilities."""


@cli.command("setup")
def cmd_setup() -> None:
    """Download and extract a fresh ComfyUI portable install."""
    general = load_config().get("general", {})
    try:
        path = setup_comfyui(
            portable_url=general.get("comfyui_portable_url"),
            install_folder=general.get("comfyui_install_folder"),
        )
    except (OSError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e)) from e
    click.echo(f"ComfyUI is ready in: {path}")


if __name__ == "__main__":
    cli()
