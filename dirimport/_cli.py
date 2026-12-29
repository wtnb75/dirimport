import os

import click

from . import gen
from ._version import VERSION


@click.group(invoke_without_command=True)
@click.version_option(VERSION)
@click.pass_context
def cli(ctx):
    if ctx.invoked_subcommand is None:
        print(ctx.get_help())


@cli.command("diff")
@click.argument("path", type=click.Path(exists=True, dir_okay=True, file_okay=False))
@click.option("--filename", default="__init__.py")
@click.option(
    "--skip-parents",
    is_flag=True,
    help="Skip directories with no Python modules of their own.",
)
def diffcmd(path, filename, skip_parents):
    data = gen.dig(path)
    click.echo(
        "\n".join(
            f.rstrip()
            for f in gen.diff(data, path, filename, skip_parents=skip_parents)
        )
    )


@cli.command("generate")
@click.argument("path", type=click.Path(exists=True, dir_okay=True, file_okay=False))
@click.option("--filename", default="__init__.py")
@click.option(
    "--skip-parents",
    is_flag=True,
    help="Skip directories with no Python modules of their own.",
)
def generatecmd(path, filename, skip_parents):
    data = gen.dig(path)
    gen.generate(data, path, filename, skip_parents=skip_parents)


@cli.command()
@click.argument("path", type=click.Path(exists=True, dir_okay=True, file_okay=False))
def dig(path):
    data = gen.dig(path)
    print(data)


@cli.command("eval")
@click.argument("path", type=click.Path(exists=True, dir_okay=True, file_okay=False))
@click.argument("expr")
def evalcmd(path, expr):
    bn = os.path.basename(path)
    globals()[bn] = gen.importall(path)
    click.echo(eval(expr))


if __name__ == "__main__":
    cli()
