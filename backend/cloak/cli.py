"""Command line: ``cloak serve``, ``cloak demo generate``, ``cloak demo load``."""

import argparse
import logging
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="cloak")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("serve", help="Démarre l'API (localhost en mode mac).")
    demo = sub.add_parser("demo", help="Projet de démonstration fictif Nova Industrie.")
    demo_sub = demo.add_subparsers(dest="demo_cmd", required=True)
    gen = demo_sub.add_parser("generate", help="Génère les fichiers fictifs.")
    gen.add_argument("out", type=Path)
    load = demo_sub.add_parser("load", help="Crée le projet et importe les fichiers générés.")
    load.add_argument("src", type=Path)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

    if args.cmd == "serve":
        import uvicorn

        from cloak.config import get_settings
        from cloak.main import create_app

        s = get_settings()
        uvicorn.run(create_app(s), host=s.host, port=s.port, log_level="info", access_log=False)
        return 0
    if args.demo_cmd == "generate":
        from cloak.demo.generate import generate

        for path in generate(args.out):
            print(path)
        return 0
    if args.demo_cmd == "load":
        from cloak.demo.load import load_demo

        project_id = load_demo(args.src)
        print(f"Projet Nova Industrie créé : {project_id}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
