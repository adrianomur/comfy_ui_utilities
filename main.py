import sys
import click

from commands.setup_comfyui import setup_comfyui
from config import load_config


def _get_config():
    return load_config()


@click.group(
    name="comfyui-model-downloader",
    invoke_without_command=True,
    no_args_is_help=True,
)
@click.pass_context
def cli(ctx: click.Context) -> None:
    """ComfyUI utilities."""
    ctx.ensure_object(dict)
    ctx.obj["config"] = _get_config()


@cli.command("setup", help="Download and extract a fresh ComfyUI portable install")
@click.pass_context
def cmd_setup(ctx: click.Context) -> None:
    general_config = ctx.obj["config"].get("general", {})
    try:
        path = setup_comfyui(
            general_config.get("comfyui_portable_url"),
            general_config.get("comfyui_install_folder"),
        )
    except (OSError, ValueError, RuntimeError) as e:
        click.echo(f"Error: {e}", err=True)
        raise SystemExit(1)
    click.echo(f"ComfyUI is ready in: {path}")


def main(argv: list[str] | None = None) -> int:
    exit_code = cli.main(args=argv, standalone_mode=False)
    return exit_code if exit_code is not None else 0


if __name__ == "__main__":
    raise SystemExit(main())
