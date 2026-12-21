"""CLI: `python -m radar <ordre>`.

Ordres:
  daily     [--date D] [--offline] [--market ES ...] [--genre urbana ...]
            Ingesta, detecció, context, alertes i informe en un sol pas.
  seed      Resol les llavors de radar/seeds.csv a MusicBrainz.
  ingest    Visites de Wikipedia i esdeveniments de MusicBrainz (+ descobriment).
  report    Regenera l'informe del dia a partir de la base local.
  evaluate  Backtest A–E amb l'històric disponible.
  status    Resum de la base local.
  pilot     Matriu de cobertura del pilot (pilot/matriu_cobertura.csv) i taula per ciutat.
  importar-vendes FITXER.csv [--sintetic]   Importa vendes agregades d'una sala (pilot/LLEGEIX-ME.md).

Opcions comunes: --db data/radar.sqlite. Deezer no s'ingereix: els seus termes prohibeixen
fer-ne còpies locals (vegeu docs/fonts.md).
"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from . import db, pipeline


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m radar")
    ap.add_argument("command", choices=["daily", "seed", "ingest", "report", "evaluate", "status",
                                        "pilot", "importar-vendes"])
    ap.add_argument("fitxer", nargs="?", help="CSV per a importar-vendes")
    ap.add_argument("--sintetic", action="store_true", help="marca la importació com a sintètica")
    ap.add_argument("--db", default=str(db.DEFAULT_PATH))
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--offline", action="store_true", help="només memòria cau local")
    ap.add_argument("--market", action="append", help="filtre de l'informe (ES, NL, LANG:ca...)")
    ap.add_argument("--genre", action="append", help="filtre de l'informe (urbana, electronica...)")
    ap.add_argument("--discover", type=int, default=10, help="col·laboradors nous per execució")
    ap.add_argument("--no-gdelt", action="store_true", help="no consultar notícies")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    from .http import Client
    conn = db.connect(args.db)
    client = Client(offline=args.offline)
    log = pipeline.RunLog()
    today = args.date

    if args.command == "status":
        for t in ("artists", "external_ids", "observations", "events", "signals", "alerts"):
            print(f"{t}: {conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]}")
        return 0
    if args.command == "importar-vendes":
        from . import venues
        if not args.fitxer:
            ap.error("cal indicar el fitxer CSV")
        rep = venues.import_csv(conn, args.fitxer, source_label=args.fitxer, synthetic=args.sintetic)
        print(rep)
        print(f"artistes enllaçats: {venues.link_artists(conn)}")
        return 0
    if args.command == "pilot":
        from . import pilot
        rows = pilot.matrix(conn, today)
        print(f"Matriu: {pilot.write_matrix(rows)}")
        print("\nMostra completa\n" + "\n".join(pilot.city_table(rows)))
        print("\nEmergents\n" + "\n".join(pilot.city_table(rows, "emergent")))
        return 0
    if args.command in ("seed", "daily"):
        pipeline.seed(conn, client, today, log)
    if args.command in ("ingest", "daily"):
        pipeline.ingest_pageviews(conn, client, today, log)
        pipeline.ingest_mb_events(conn, client, log, discover_limit=args.discover, today=today)
        from . import pilot
        pilot.ingest_listenbrainz(conn, client, log)
        pilot.ingest_agendas(conn, client, today, log)
        if not args.no_gdelt:
            from . import run
            run.ingest_news(conn, client, today, log)
    if args.command == "evaluate":
        from . import run
        print(run.evaluate_report(conn, today))
        return 0
    if args.command in ("daily", "report"):
        from . import run
        if args.command == "daily":
            run.detect_and_alert(conn, today, log)
        path = run.write_report(conn, today, client, log, args.market, args.genre)
        print(f"Informe: {path}")
    for n in log.notes:
        print(f"· {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
