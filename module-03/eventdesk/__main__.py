"""Command-line entry point: python -m eventdesk --help."""

import argparse
import json
import sys
from pathlib import Path

from eventdesk.config import ROOT, Settings
from eventdesk.evaluation import evaluate
from eventdesk.service import EventDesk


def main():
    parser = argparse.ArgumentParser(description="EventDesk local RAG assistant")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("ingest", help="Embed source documents and rebuild the local index")
    commands.add_parser("inspect", help="Show the index and verify that source files match")
    ask = commands.add_parser("ask", help="Retrieve sources and generate an answer")
    ask.add_argument("question")
    search = commands.add_parser("search", help="Show vector retrieval without an LLM call")
    search.add_argument("question")
    evaluation = commands.add_parser("evaluate", help="Run annotated development questions")
    evaluation.add_argument("--retrieval-only", action="store_true")
    evaluation.add_argument("--cases", type=Path, default=ROOT / "evaluation" / "questions.json")
    evaluation.add_argument("--output", type=Path, default=ROOT / "evaluation" / "latest.json")
    args = parser.parse_args()
    app = None
    try:
        app = EventDesk(Settings.from_env())
        if args.command == "ingest":
            result = app.ingest()
        elif args.command == "inspect":
            result = app.check_index()
        elif args.command == "ask":
            result = app.ask(args.question)
        elif args.command == "search":
            from dataclasses import asdict

            result = [asdict(hit) for hit in app.retrieve(args.question)]
        else:
            report = evaluate(app, args.cases, args.output, args.retrieval_only)
            return int(report["summary"]["errors"] > 0)
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    except (RuntimeError, ValueError) as exc:
        print(f"EventDesk: {exc}", file=sys.stderr)
        return 1
    finally:
        if app is not None:
            app.close()


if __name__ == "__main__":
    raise SystemExit(main())
