#!/usr/bin/env python3
"""CLI tool to list Google NotebookLM notebooks via browser automation."""

import json
import sys

import click
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from rich.console import Console
from rich.table import Table

NOTEBOOKLM_URL = "https://notebooklm.google.com"
USER_DATA_DIR_DEFAULT = "~/.notebooklm-cli/browser-data"


@click.group()
@click.option(
    "--user-data-dir",
    default=USER_DATA_DIR_DEFAULT,
    show_default=True,
    help="Browser profile directory (persists login session).",
)
@click.option("--headless/--no-headless", default=True, help="Run browser in headless mode.")
@click.pass_context
def cli(ctx, user_data_dir, headless):
    """Interact with Google NotebookLM from the command line."""
    ctx.ensure_object(dict)
    ctx.obj["user_data_dir"] = user_data_dir
    ctx.obj["headless"] = headless


@cli.command()
@click.pass_context
def login(ctx):
    """Open a browser window to log in to Google (session is saved)."""
    import os

    user_data_dir = os.path.expanduser(ctx.obj["user_data_dir"])
    console = Console()

    console.print("[bold]Opening browser for Google login...[/bold]")
    console.print("Log in to your Google account, then close the browser window.")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir,
            headless=False,
            channel="chromium",
        )
        page = context.new_page()
        page.goto(NOTEBOOKLM_URL)

        console.print("[dim]Waiting for you to log in and close the browser...[/dim]")
        try:
            page.wait_for_event("close", timeout=300_000)
        except PlaywrightTimeout:
            pass
        context.close()

    console.print("[green]Login session saved.[/green]")


@cli.command(name="list")
@click.option("--json-output", "-j", is_flag=True, help="Output as JSON.")
@click.option("--timeout", "-t", default=30, help="Timeout in seconds for page load.")
@click.pass_context
def list_notebooks(ctx, json_output, timeout):
    """List all notebooks in your NotebookLM account."""
    import os

    user_data_dir = os.path.expanduser(ctx.obj["user_data_dir"])
    headless = ctx.obj["headless"]
    console = Console(stderr=True)

    if not os.path.exists(user_data_dir):
        console.print(
            "[red]No saved session found. Run 'notebooklm login' first.[/red]"
        )
        sys.exit(1)

    console.print("[dim]Launching browser...[/dim]")

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir,
            headless=headless,
            channel="chromium",
        )
        page = context.new_page()

        try:
            page.goto(NOTEBOOKLM_URL, wait_until="networkidle", timeout=timeout * 1000)
        except PlaywrightTimeout:
            console.print("[red]Timed out loading NotebookLM.[/red]")
            context.close()
            sys.exit(1)

        # Wait for notebook cards to appear on the homepage
        try:
            page.wait_for_selector(
                'a[href*="/notebook/"]', timeout=timeout * 1000
            )
        except PlaywrightTimeout:
            console.print(
                "[yellow]No notebooks found (or page structure changed).[/yellow]"
            )
            context.close()
            sys.exit(0)

        notebooks = page.evaluate(
            """
            () => {
                const cards = document.querySelectorAll('a[href*="/notebook/"]');
                return Array.from(cards).map(card => {
                    const titleEl = card.querySelector('h2, h3, [class*="title"], [class*="Title"]');
                    const dateEl = card.querySelector('time, [class*="date"], [class*="Date"], [class*="time"]');
                    const href = card.getAttribute('href') || '';
                    const idMatch = href.match(/notebook\\/([^/?#]+)/);
                    return {
                        id: idMatch ? idMatch[1] : '',
                        title: titleEl ? titleEl.textContent.trim() : card.textContent.trim().slice(0, 80),
                        date: dateEl ? dateEl.textContent.trim() : '',
                        url: href.startsWith('http') ? href : 'https://notebooklm.google.com' + href,
                    };
                });
            }
            """
        )

        context.close()

    if json_output:
        click.echo(json.dumps(notebooks, indent=2))
    else:
        if not notebooks:
            console.print("[yellow]No notebooks found.[/yellow]")
            return

        table = Table(title="NotebookLM Notebooks")
        table.add_column("#", style="dim", width=4)
        table.add_column("Title", style="bold")
        table.add_column("Date", style="cyan")
        table.add_column("ID", style="dim")

        for i, nb in enumerate(notebooks, 1):
            table.add_row(str(i), nb["title"], nb["date"], nb["id"])

        out = Console()
        out.print(table)
        out.print(f"\n[dim]{len(notebooks)} notebook(s) found.[/dim]")


if __name__ == "__main__":
    cli()
