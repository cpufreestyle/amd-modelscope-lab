"""Command line entry points."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .article import render_article
from .benchmark import run_suite
from .client import list_models
from .config import ConfigError, TARGETS, get_token, select_targets, token_fingerprint
from .prompts import select_scenarios
from .report import write_report


def _print(message: str = "") -> None:
    print(message)


def latest_run(root: Path = Path("outputs")) -> Path:
    if not root.exists():
        raise FileNotFoundError("No outputs/ directory yet. Run a benchmark first.")
    candidates = [
        path
        for path in root.iterdir()
        if path.is_dir() and (path / "manifest.json").exists()
    ]
    if not candidates:
        raise FileNotFoundError("No run directories found under outputs/.")
    return max(candidates, key=lambda path: (path / "manifest.json").stat().st_mtime)


def cmd_doctor(args: argparse.Namespace) -> int:
    _print(f"amd-lab {__version__}")
    _print(f"python  {sys.version.split()[0]}")
    token = get_token(required=False)
    _print(f"token   {token_fingerprint(token)}")
    _print("")
    failures = 0
    for target in TARGETS.values():
        _print(f"[{target.key}] {target.label}")
        _print(f"  model    {target.model}")
        _print(f"  hardware {target.hardware}")
        _print(f"  base_url {target.base_url}")
        if not token:
            _print("  network  skipped (no token)")
            continue
        try:
            status, payload = list_models(target, token)
        except Exception as exc:  # noqa: BLE001 - doctor should report, not crash
            _print(f"  network  ERROR {exc.__class__.__name__}: {exc}")
            failures += 1
            continue
        if status == 200 and isinstance(payload, dict):
            models = payload.get("data") or payload.get("models") or []
            _print(f"  network  HTTP 200, {len(models)} model(s) visible")
        else:
            _print(f"  network  HTTP {status}")
            failures += 1
    return 1 if failures else 0


def cmd_run(args: argparse.Namespace) -> int:
    targets = select_targets(args.models)
    scenarios = select_scenarios(args.scenarios, args.profile)
    planned = len(targets) * len(scenarios)
    max_calls = args.max_calls
    if max_calls is None:
        max_calls = 10 if args.profile == "free" else 20
    if planned > max_calls:
        raise ConfigError(
            f"Plan would make {planned} calls, above --max-calls={max_calls}."
        )

    mode = "mock" if args.mock else "live"
    token = ""
    if mode == "live":
        token = get_token()
        _print(f"Live plan: {planned} call(s), token {token_fingerprint(token)}")
        _print("Matrix:")
        for target in targets:
            _print(f"  - {target.label}: {', '.join(s.key for s in scenarios)}")
        if not args.yes:
            if not sys.stdin.isatty():
                raise ConfigError("Live run needs --yes in a non-interactive shell.")
            answer = input(f"Type 'yes' to make {planned} live API call(s): ").strip()
            if answer != "yes":
                _print("Aborted; no calls were made.")
                return 1
    else:
        _print(f"Mock plan: {planned} call(s); no network access.")

    out_dir = Path(args.out) if args.out else None
    run_dir = run_suite(
        targets=targets,
        scenarios=scenarios,
        token=token,
        out_dir=out_dir,
        mode=mode,
        profile=args.profile,
        include_usage=args.include_usage,
        max_calls=max_calls,
        resume=args.resume,
        timeout_s=args.timeout,
        progress=_print,
    )
    payload = write_report(run_dir)
    _print("")
    _print(f"Run directory: {run_dir}")
    _print(f"Report:        {run_dir / 'report.md'}")
    for row in payload["summary"]:
        _print(
            f"{row['label']}: {row['ok']}/{row['calls']} ok, "
            f"pass={row['passed']}/{row['scored']}, "
            f"TTFT p50={row['ttft_p50_ms']} ms"
        )
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    run_dir = Path(args.run) if args.run else latest_run()
    write_report(run_dir)
    out_path = Path(args.out)
    render_article(
        run_dir,
        template_path=Path(args.template),
        out_path=out_path,
        allow_mock=args.allow_mock,
    )
    _print(f"Report:  {run_dir / 'report.md'}")
    _print(f"Chart:   {run_dir / 'benchmark.png'}")
    _print(f"Article: {out_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="amd-lab",
        description="Reproducible benchmark harness for AMD-hosted ModelScope Model APIs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="Check dependencies, token and endpoints.")
    doctor.set_defaults(func=cmd_doctor)

    run = sub.add_parser("run", help="Run the scenario matrix.")
    run.add_argument("--models", help="Comma-separated targets: glm,deepseek.")
    run.add_argument("--scenarios", help="Comma-separated scenario keys.")
    run.add_argument("--profile", choices=("free", "full"), default="free")
    run.add_argument("--out", help="Output run directory.")
    run.add_argument("--mock", action="store_true", help="Offline rehearsal; no network.")
    run.add_argument("--yes", action="store_true", help="Confirm live calls without prompting.")
    run.add_argument("--include-usage", action="store_true", help="Ask the server for stream usage.")
    run.add_argument(
        "--max-calls",
        type=int,
        default=None,
        help="Hard call guard (default: 10 for free, 20 for full).",
    )
    run.add_argument("--resume", action="store_true", help="Skip already successful cells.")
    run.add_argument("--timeout", type=float, default=600.0, help="Per-request timeout in seconds.")
    run.set_defaults(func=cmd_run)

    render = sub.add_parser("render", help="Rebuild report and article from a run.")
    render.add_argument("--run", help="Run directory; defaults to the newest under outputs/.")
    render.add_argument("--out", default="article/amd-model-api-practice.md")
    render.add_argument("--template", default="article/template.md")
    render.add_argument("--allow-mock", action="store_true", help="Allow a mock-data preview.")
    render.set_defaults(func=cmd_render)
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001 - older consoles may not support it
            pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ConfigError, FileNotFoundError, ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
