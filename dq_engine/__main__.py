"""Point d'entrée : python -m dq_engine <commande>"""
import argparse
import logging

from . import db
from .config import ROOT, load_config, load_rules


def main(argv=None):
    p = argparse.ArgumentParser(prog="dq_engine", description="Moteur Data Quality du référentiel client")
    p.add_argument("--config", help="chemin d'un config.yaml alternatif")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("init", help="crée la base, le schéma et charge les référentiels")
    s.add_argument("--reset", action="store_true", help="supprime et recrée toutes les tables")
    s = sub.add_parser("run", help="exécute les contrôles et historise un snapshot")
    s.add_argument("--as-of", help="date du snapshot (AAAA-MM-JJ), défaut : aujourd'hui")
    s.add_argument("--export", action="store_true", help="exporte ensuite les tables en CSV")
    sub.add_parser("export", help="exporte les tables DQ en CSV pour Power BI")
    s = sub.add_parser("apply-corrections", help="applique les corrections automatiques au référentiel")
    s.add_argument("--execute", action="store_true", help="sans ce flag : simulation (aucune écriture)")
    sub.add_parser("ddl", help="génère sql/ddl_sqlserver.sql")
    sub.add_parser("catalogue", help="génère docs/catalogue_regles.md")
    args = p.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = load_config(args.config)

    if args.cmd == "ddl":
        out = ROOT / "sql" / "ddl_sqlserver.sql"
        out.parent.mkdir(exist_ok=True)
        out.write_text("-- Schéma généré depuis dq_engine/db.py\n\n" + db.ddl("mssql"), encoding="utf-8")
        print(f"DDL écrit dans {out}")
        return
    if args.cmd == "catalogue":
        return write_catalogue(cfg)

    engine = db.get_engine(cfg)
    if args.cmd == "init":
        db.init_schema(engine, reset=args.reset)
        print("Schéma initialisé.")
    elif args.cmd == "run":
        from .runner import run
        print(run(engine, cfg, args.as_of))
        if args.export:
            from .export import export_csv
            print(f"Export CSV : {export_csv(engine, cfg)}")
    elif args.cmd == "export":
        from .export import export_csv
        print(f"Export CSV : {export_csv(engine, cfg)}")
    elif args.cmd == "apply-corrections":
        from .corrections import apply_auto_corrections
        corr = apply_auto_corrections(engine, execute=args.execute)
        verbe = "appliquées" if args.execute else "à appliquer (simulation, ajoutez --execute)"
        print(f"{len(corr)} corrections {verbe}")
        if not corr.empty:
            print(corr.groupby("type_correction").size().to_string())


def write_catalogue(cfg):
    rules = load_rules(cfg).sort_values(["domaine", "gravite_ordre", "rule_id"])
    lines = ["# Catalogue des règles de contrôle qualité", "",
             f"{len(rules)} règles — généré depuis `config/rules.yaml` (`python -m dq_engine catalogue`).", ""]
    for dom, g in rules.groupby("domaine", sort=False):
        lines += [f"## {dom}", "", "| Règle | Libellé | Dimension | Gravité (poids) | Champ | Population | Description |",
                  "|---|---|---|---|---|---|---|"]
        lines += [f"| `{r.rule_id}` | {r.nom} | {r.dimension} | {r.gravite_libelle} ({r.poids:g}) | `{r.champ}` | "
                  f"{r.population} | {r.description} |" for r in g.itertuples()]
        lines.append("")
    out = ROOT / "docs" / "catalogue_regles.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Catalogue écrit dans {out}")


if __name__ == "__main__":
    main()
