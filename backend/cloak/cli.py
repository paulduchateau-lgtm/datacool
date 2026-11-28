"""Command line: ``cloak serve``, ``cloak demo generate|load|benchmark``."""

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
    bench = demo_sub.add_parser("benchmark", help="Mesure la détection sur les jeux annotés.")
    bench.add_argument("src", type=Path)
    bench.add_argument("--model", default=None, help="Modèle GLiNER (par défaut : aucun)")
    bench.add_argument("--models-dir", type=Path, default=None)
    db = sub.add_parser("db", help="Schéma de la base (migrations).")
    db_sub = db.add_subparsers(dest="db_cmd", required=True)
    db_sub.add_parser("status", help="Révision actuelle, révision attendue, écarts.")
    db_sub.add_parser("upgrade", help="Applique les migrations (sauvegarde avant).")
    rev = db_sub.add_parser("revision", help="Développement : crée une migration depuis les modèles.")
    rev.add_argument("-m", "--message", required=True)
    api = sub.add_parser("api", help="Contrat de l'API.")
    api_sub = api.add_subparsers(dest="api_cmd", required=True)
    api_sub.add_parser("openapi", help="Écrit le contrat OpenAPI v1 (docs/openapi-v1.json).")
    models = sub.add_parser("models", help="Modèles de détection locaux.")
    models_sub = models.add_subparsers(dest="models_cmd", required=True)
    dl = models_sub.add_parser("download", help="Télécharge un modèle (installation uniquement).")
    dl.add_argument("name", nargs="?", default="gliner_multi-v2.1")
    models_sub.add_parser("list", help="Modèles connus et installés.")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

    if args.cmd == "serve":
        import uvicorn

        from cloak.config import get_settings
        from cloak.main import create_app

        s = get_settings()
        uvicorn.run(create_app(s), host=s.host, port=s.port, log_level="info", access_log=False)
        return 0
    if getattr(args, "demo_cmd", None) == "generate":
        from cloak.demo.generate import generate

        for path in generate(args.out):
            print(path)
        return 0
    if args.cmd == "api":
        from cloak.contract import write_openapi

        print(write_openapi())
        return 0
    if args.cmd == "db":
        from sqlalchemy import create_engine

        from cloak import migrate
        from cloak.config import get_settings

        if args.db_cmd == "revision":
            migrate.new_revision(args.message)
            return 0
        settings = get_settings()
        engine = create_engine(f"sqlite:///{settings.db_path}")
        if args.db_cmd == "upgrade":
            print(migrate.upgrade(engine, settings.db_path))
        else:
            print(f"actuelle : {migrate.current(engine) or 'aucune'}  attendue : {migrate.head()}")
            print(f"écarts avec les modèles : {len(migrate.diff(engine))}")
        return 0
    if args.cmd == "models":
        from cloak.config import get_settings
        from cloak.ner.catalog import MODELS
        from cloak.ner.download import download, is_installed

        root = get_settings().model_root
        if args.models_cmd == "download":
            print(download(root, args.name))
        else:
            for name, spec in MODELS.items():
                state = "installé" if is_installed(root, name) else "absent"
                print(f"{name}\t{spec.licence}\t{spec.revision[:12]}\t{state}")
        return 0
    if getattr(args, "demo_cmd", None) == "benchmark":
        import json

        from cloak.demo.benchmark import run

        print(json.dumps(run(args.src, args.model, args.models_dir), ensure_ascii=False, indent=2))
        return 0
    if getattr(args, "demo_cmd", None) == "load":
        from cloak.demo.load import load_demo

        project_id = load_demo(args.src)
        print(f"Projet Nova Industrie créé : {project_id}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
