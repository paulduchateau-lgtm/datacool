"""Command line: ``datacool serve``, ``datacool demo generate|load|benchmark``."""

import argparse
import logging
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="datacool")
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
    perf = demo_sub.add_parser("perf", help="Mesure de performance d'un scénario de la spécification.")
    perf.add_argument("scenario")
    perf.add_argument("--models-dir", type=Path, default=None)
    db = sub.add_parser("db", help="Schéma de la base (migrations).")
    db_sub = db.add_subparsers(dest="db_cmd", required=True)
    db_sub.add_parser("status", help="Révision actuelle, révision attendue, écarts.")
    db_sub.add_parser("upgrade", help="Applique les migrations (sauvegarde avant).")
    rev = db_sub.add_parser("revision", help="Développement : crée une migration depuis les modèles.")
    rev.add_argument("-m", "--message", required=True)
    acc = sub.add_parser("accounts", help="Comptes de service (mode serveur).")
    acc_sub = acc.add_subparsers(dest="acc_cmd", required=True)
    acc_new = acc_sub.add_parser("create", help="Crée un compte ; le jeton n'est affiché qu'une fois.")
    acc_new.add_argument("name")
    acc_new.add_argument("--scope", action="append", required=True, dest="scopes")
    acc_new.add_argument("--project", action="append", dest="projects",
                         help="Limite le compte à ce projet (répétable). Par défaut : tous.")
    acc_sub.add_parser("list", help="Liste les comptes.")
    acc_rev = acc_sub.add_parser("revoke", help="Révoque un compte.")
    acc_rev.add_argument("name")
    bk = sub.add_parser("backup", help="Sauvegardes (sans la clé maîtresse).")
    bk_sub = bk.add_subparsers(dest="bk_cmd", required=True)
    bk_new = bk_sub.add_parser("create", help="Crée une archive cohérente, même en fonctionnement.")
    bk_new.add_argument("destination", type=Path)
    bk_ver = bk_sub.add_parser("verify", help="Vérifie une archive avec la clé maîtresse configurée.")
    bk_ver.add_argument("archive", type=Path)
    bk_res = bk_sub.add_parser("restore", help="Restaure dans un dossier de données vide.")
    bk_res.add_argument("archive", type=Path)
    keys = sub.add_parser("keys", help="Rotation des clés (service arrêté).")
    keys_sub = keys.add_subparsers(dest="keys_cmd", required=True)
    keys_sub.add_parser("rotate-master", help="Nouvelle clé maîtresse (sauvegarde de la base avant).")
    kp = keys_sub.add_parser("rotate-project", help="Nouvelle clé de données pour un projet.")
    kp.add_argument("project_id")
    api = sub.add_parser("api", help="Contrat de l'API.")
    api_sub = api.add_subparsers(dest="api_cmd", required=True)
    api_sub.add_parser("openapi", help="Écrit le contrat OpenAPI v1 (docs/openapi-v1.json).")
    models = sub.add_parser("models", help="Modèles de détection locaux.")
    models_sub = models.add_subparsers(dest="models_cmd", required=True)
    dl = models_sub.add_parser("download", help="Télécharge un modèle (installation uniquement).")
    dl.add_argument("name", nargs="?", default="gliner_multi-v2.1")
    models_sub.add_parser("list", help="Modèles connus et installés.")
    ox = models_sub.add_parser("export-onnx", help="Exporte un modèle installé en ONNX (fp32 et int8), localement.")
    ox.add_argument("name", nargs="?", default="gliner_multi-v2.1")
    ar = models_sub.add_parser("archive", help="Construit l'archive du modèle pour l'application Mac (ADR 0024).")
    ar.add_argument("out", type=Path, help="Fichier .tar à écrire.")
    ar.add_argument("name", nargs="?", default="gliner_multi-v2.1")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")

    if args.cmd == "serve":
        import uvicorn

        from datacool.config import get_settings
        from datacool.main import create_app

        from datacool.security.logs import install

        s = get_settings()
        install(s.log_exception_details)
        # log_config=None: uvicorn keeps the redacting formatter instead of its own.
        uvicorn.run(create_app(s), host=s.host, port=s.port, log_level="info", access_log=False, log_config=None)
        return 0
    if getattr(args, "demo_cmd", None) == "generate":
        from datacool.demo.generate import generate

        for path in generate(args.out):
            print(path)
        return 0
    if args.cmd == "accounts":
        from datacool.accounts import service
        from datacool.config import get_settings
        from datacool.db import init_engine, session_factory

        settings = get_settings()
        init_engine(f"sqlite:///{settings.db_path}", settings.db_path)
        with session_factory()() as s:
            if args.acc_cmd == "create":
                account, token = service.create(s, args.name, args.scopes, args.projects)
                print(f"Compte {account.name} ({', '.join(account.scopes)}). Jeton, affiché une seule fois :")
                print(token)
            elif args.acc_cmd == "list":
                for a in service.listing(s):
                    print(f"{a.name}\t{','.join(a.scopes)}\t{'révoqué' if a.revoked_at else 'actif'}")
            else:
                account = next((a for a in service.listing(s) if a.name == args.name and not a.revoked_at), None)
                if account is None:
                    print("Compte introuvable.")
                    return 1
                service.revoke(s, account.id)
                print(f"Compte {args.name} révoqué.")
        return 0
    if args.cmd == "backup":
        import json

        from datacool import backup
        from datacool.config import get_settings
        from datacool.vault.master_key import load_master_key

        settings = get_settings()
        settings.tmp_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            if args.bk_cmd == "create":
                print(backup.create(settings, args.destination))
            elif args.bk_cmd == "verify":
                print(json.dumps(backup.verify(settings, args.archive, load_master_key(settings)), indent=2))
            else:
                backup.restore(settings, args.archive)
                print(f"Restauré dans {settings.data_dir}")
        except backup.BackupError as exc:
            print(f"Échec : {exc}")
            return 1
        return 0
    if args.cmd == "keys":
        import json

        from datacool.config import get_settings
        from datacool.db import init_engine
        from datacool.vault import keys_cli

        settings = get_settings()
        init_engine(f"sqlite:///{settings.db_path}", settings.db_path)
        if args.keys_cmd == "rotate-master":
            print(json.dumps(keys_cli.rotate_master_key(settings)))
        else:
            print(json.dumps(keys_cli.rotate_project_key(settings, args.project_id)))
        return 0
    if args.cmd == "api":
        from datacool.contract import write_openapi

        print(write_openapi())
        return 0
    if args.cmd == "db":
        from sqlalchemy import create_engine

        from datacool import migrate
        from datacool.config import get_settings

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
        from datacool.config import get_settings
        from datacool.ner.catalog import MODELS
        from datacool.ner.download import download, is_installed

        root = get_settings().model_root
        if args.models_cmd == "download":
            print(download(root, args.name))
        elif args.models_cmd == "export-onnx":
            from datacool.ner.download import export_onnx

            print(export_onnx(root, args.name))
        elif args.models_cmd == "archive":
            from datacool.ner.archive import build

            size, sha256 = build(root / args.name, args.name, args.out)
            print(f"{args.out}\ttaille {size}\tsha256 {sha256}")
        else:
            for name, spec in MODELS.items():
                state = "installé" if is_installed(root, name) else "absent"
                print(f"{name}\t{spec.licence}\t{spec.revision[:12]}\t{state}")
        return 0
    if getattr(args, "demo_cmd", None) == "benchmark":
        import json

        from datacool.demo.benchmark import run

        print(json.dumps(run(args.src, args.model, args.models_dir), ensure_ascii=False, indent=2))
        return 0
    if getattr(args, "demo_cmd", None) == "perf":
        import json

        from datacool.demo.perf import run as run_perf

        print(json.dumps(run_perf(args.scenario, args.models_dir)))
        return 0
    if getattr(args, "demo_cmd", None) == "load":
        from datacool.demo.load import load_demo

        project_id = load_demo(args.src)
        print(f"Projet Nova Industrie créé : {project_id}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
