"""Owj CLI — discover trends and generate content ideas."""
from __future__ import annotations

import asyncio
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from owj import __author__, __creator_url__, __version__
from owj.config import load_settings
from owj.engine import OwjEngine

app = typer.Typer(
    name="owj",
    help="Owj (اوج) — cross-platform trend discovery for content creators. Created by @qyyur.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


def _banner() -> None:
    console.print(
        f"[bold]Owj[/bold] [dim]v{__version__}[/dim]  ·  created by [cyan]@{__author__}[/cyan] ([link={__creator_url__}]{__creator_url__}[/link])"
    )


def version_callback(value: bool) -> None:
    if value:
        _banner()
        raise typer.Exit()


@app.callback()
def main_callback(
    version: Optional[bool] = typer.Option(
        None, "--version", "-V", callback=version_callback, is_eager=True, help="Show version and exit."
    ),
) -> None:
    """Owj — trend discovery across YouTube, TikTok and Instagram."""


@app.command("discover")
def discover_cmd(
    query: str = typer.Option("", "--query", "-q", help="Niche / keyword filter."),
    region: str = typer.Option("US", "--region", "-r", help="Region code (US, IR, GB, …)."),
    category: str = typer.Option("", "--category", "-c", help="YouTube category id (optional)."),
    platforms: str = typer.Option("all", "--platforms", "-p", help="Comma list: youtube,tiktok,instagram or all."),
    limit: int = typer.Option(25, "--limit", "-n", help="Max ranked items."),
    json_out: bool = typer.Option(False, "--json", help="Print JSON instead of a table."),
    no_cache: bool = typer.Option(False, "--no-cache", help="Bypass the disk cache."),
) -> None:
    """Pull and rank trending videos / hashtags across platforms."""
    settings = load_settings()
    engine = OwjEngine(settings)
    report = asyncio.run(
        engine.discover(
            query=query, region=region, category=category,
            platforms=platforms, limit=limit, use_cache=not no_cache,
        )
    )
    if json_out:
        console.print_json(data=report.to_dict())
        return

    _banner()
    console.print()
    for s in report.statuses:
        mark = "[green]ok[/green]" if s.ok else "[red]fail[/red]"
        console.print(
            f"  {s.platform.label:10} {mark}  ·  {s.count} rows  ·  {s.source}  ·  {s.freshness}"
            + (f"  ·  [dim]{s.note}[/dim]" if s.note else "")
        )
    console.print()

    table = Table(show_header=True, header_style="bold", pad_edge=False)
    table.add_column("#", style="dim", width=3)
    table.add_column("Score", justify="right", width=6)
    table.add_column("Momentum", width=11)
    table.add_column("Platform", width=10)
    table.add_column("Title")
    table.add_column("Views", justify="right", width=10)
    table.add_column("v/h", justify="right", width=8)

    for it in report.items:
        table.add_row(
            str(it.rank),
            f"{it.score:.0f}",
            it.momentum.value,
            it.raw.platform.label,
            (it.raw.title[:64] + "…") if len(it.raw.title) > 65 else it.raw.title,
            f"{it.raw.views:,}",
            f"{it.velocity:,.0f}",
        )
    console.print(table)
    if not settings.youtube_ready and not settings.demo_mode:
        console.print(
            "\n[yellow]Tip:[/yellow] set [bold]YOUTUBE_API_KEY[/bold] for live YouTube trends. "
            "TikTok / Instagram rows are labelled sample data (no keyless live source)."
        )


@app.command("ideas")
def ideas_cmd(
    query: str = typer.Option("", "--query", "-q", help="Niche / keyword filter."),
    region: str = typer.Option("US", "--region", "-r", help="Region code."),
    platforms: str = typer.Option("all", "--platforms", "-p", help="Platforms filter."),
    limit: int = typer.Option(40, "--limit", "-n", help="Trends to consider."),
    max_ideas: int = typer.Option(6, "--max", "-m", help="How many ideas to print."),
    language: str = typer.Option("auto", "--lang", "-l", help="auto | fa | en"),
    json_out: bool = typer.Option(False, "--json", help="Print JSON."),
) -> None:
    """Turn current trends into concrete content ideas (titles, hooks, format)."""
    engine = OwjEngine()
    report, ideas = asyncio.run(
        engine.ideas(
            query=query, region=region, platforms=platforms,
            limit=limit, max_ideas=max_ideas, language=language,
        )
    )
    if json_out:
        console.print_json(data={"trends": report.to_dict(), "ideas": [i.to_dict() for i in ideas]})
        return

    _banner()
    console.print(f"\n[dim]Based on {len(report.items)} ranked trends · {len(ideas)} ideas[/dim]\n")
    for i, idea in enumerate(ideas, start=1):
        console.print(f"[bold]{i}. {idea.cluster}[/bold]  ·  {idea.platform.label}  ·  {idea.format} ({idea.length_hint})")
        console.print(f"   [dim]{idea.why}[/dim]")
        console.print("   Titles:")
        for t in idea.title_angles:
            console.print(f"     · {t}")
        console.print("   Hooks:")
        for h in idea.hook_ideas:
            console.print(f"     · {h}")
        if idea.hashtags:
            console.print("   Tags: " + " ".join(f"#{t}" for t in idea.hashtags))
        if idea.sounds:
            console.print("   Sounds: " + " · ".join(idea.sounds))
        console.print()


@app.command("serve")
def serve_cmd(
    host: Optional[str] = typer.Option(None, "--host", help="Bind host (default OWJ_HOST / 0.0.0.0)."),
    port: Optional[int] = typer.Option(None, "--port", help="Bind port (default OWJ_PORT / 8080)."),
) -> None:
    """Start the Owj HTTP API + dashboard."""
    import uvicorn

    settings = load_settings()
    h = host or settings.host
    p = port or settings.port
    _banner()
    console.print(f"Serving dashboard on http://{h}:{p}/  (API at /api/…)\n")
    uvicorn.run("owj.web.app:app", host=h, port=p, log_level="info")


@app.command("status")
def status_cmd() -> None:
    """Show which providers are ready and how."""
    settings = load_settings()
    _banner()
    console.print()
    yt = "[green]ready[/green]" if settings.youtube_ready else "[yellow]needs YOUTUBE_API_KEY[/yellow]"
    console.print(f"  YouTube    {yt}")
    from owj.providers.tiktok import live_enabled
    if live_enabled():
        console.print("  TikTok     [yellow]OWJ_TIKTOK_LIVE=1[/yellow]: tries Creative Center, falls back to labelled samples")
    else:
        console.print("  TikTok     [yellow]sample dataset only[/yellow] (no keyless TikTok trend API)")
    console.print("  Instagram  [yellow]sample dataset only[/yellow] (no public trend API without login)")
    console.print(f"  Cache      {settings.cache_dir}  (ttl {settings.cache_ttl_seconds}s)")
    console.print(f"  Demo mode  {'on' if settings.demo_mode else 'off'}")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
