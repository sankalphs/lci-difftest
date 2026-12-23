import click


@click.group(epilog="See https://example.invalid for more.")
@click.option("--color/--no-color", default=None, envvar="APP_COLOR", show_envvar=True, help="Use colors, or not. The default follows the terminal and the environment of the caller.")
def main(color):
    """Text tools for catalogs, with a description that is long enough to be wrapped at the width of the terminal."""


@main.command()
@click.argument("text")
def slug(text):
    """Print a slug."""


if __name__ == "__main__":
    main(prog_name="app")
