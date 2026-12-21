"""Informe diari en Markdown a partir de la base local (només lectura)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .db import split

SECTIONS = (("ja_creix", "Ja està creixent"), ("anticipada", "Oportunitat anticipada"),
            ("seguiment", "En seguiment"))
MARKET_NAMES = {"ES": "Espanya", "NL": "Països Baixos", "ES-CT": "Catalunya",
                "GLOBAL": "global (sense mercat)", "LANG:es": "lectors en castellà (qualsevol país)",
                "LANG:ca": "lectors en català", "LANG:nl": "lectors en neerlandès",
                "LANG:en": "lectors en anglès (qualsevol país)"}


def market_name(m: str) -> str:
    return MARKET_NAMES.get(m, m)


def _event_line(e: sqlite3.Row) -> str:
    when = e["event_date"] or e["published_at"] or "data desconeguda"
    pub = f"publicat {e['published_at'][:10]}" if e["published_at"] else "sense data de publicació"
    return (f"- [{e['outlet']}]({e['url']}) · {e['event_type']} · {e['verification']} · "
            f"data de l'esdeveniment {when} · {pub} · vist {e['observed_at'][:10]}. "
            f"«{e['evidence']}»")


def build(conn: sqlite3.Connection, as_of: str, markets: set[str] | None = None,
          genres: set[str] | None = None, meta: dict | None = None) -> str:
    meta = meta or {}
    from .alerts import ALERTS_VERSION, ensure
    ensure(conn)
    q = ("SELECT a.*, r.name, r.genres, d.data_quality, d.growth, d.local_demand FROM alerts a "
         "JOIN artists r USING(artist_id) LEFT JOIN alert_details d USING(alert_id) "
         "WHERE a.as_of=? AND a.rules_version LIKE ?")
    alerts = [a for a in conn.execute(q, (as_of, f"%/{ALERTS_VERSION}")).fetchall()
              if (not markets or a["market"] in markets)
              and (not genres or set(split(a["genres"])) & genres)]
    lines = [f"# Radar CrowdMatch · {as_of}", ""]
    filt = []
    if markets:
        filt.append("mercats " + ", ".join(sorted(markets)))
    if genres:
        filt.append("gèneres " + ", ".join(sorted(genres)))
    if filt:
        lines += [f"Filtre: {'; '.join(filt)}.", ""]
    n_art = conn.execute("SELECT COUNT(*) FROM artists WHERE COALESCE(entry_reason,'') NOT LIKE '%descartat del pilot%'").fetchone()[0]
    lines += [f"Univers: {n_art} artistes. Alertes avui: {len(alerts)} (entre 0 i 5). "
              f"Regles {ALERTS_VERSION}.", ""]
    if not alerts:
        lines += ["**Cap alerta supera el llindar avui.**", ""]
    for key, title in SECTIONS:
        group = [a for a in alerts if a["section"] == key]
        lines += [f"## {title}", ""]
        if not group:
            lines += ["Cap alerta nova en aquesta secció.", ""]
            continue
        for a in group:
            lines += [f"### {a['name']} · {title} · {market_name(a['market'])}", "",
                      a["headline"], "",
                      f"- **Qualitat de les dades:** {a['data_quality'] or 'desconeguda'}",
                      f"- **Creixement observat:** {a['growth'] or 'desconegut'}",
                      f"- **Demanda local:** {a['local_demand'] or 'desconeguda'}", "",
                      f"**Què ha canviat.** {a['what_changed']}", "",
                      f"**Per què ara.** {a['why_now']}", "",
                      f"**Què ho podria invalidar.** {a['could_invalidate']}", "",
                      f"**Què faria avui?** {a['action']}", ""]
            ids = split(a["evidence_event_ids"])
            if ids:
                lines += ["Evidències:", ""]
                marks = ",".join("?" * len(ids))
                for e in conn.execute(f"SELECT * FROM events WHERE event_id IN ({marks})", ids):
                    lines.append(_event_line(e))
                lines.append("")
            lines += [f"_Regles {a['rules_version']} · variant {a['signal_variant'] or '—'}_", ""]
    discards = conn.execute(
        "SELECT r.name, d.reason FROM discards d JOIN artists r USING(artist_id) "
        "WHERE d.as_of=? AND d.rules_version LIKE ? ORDER BY r.name", (as_of, f"%/{ALERTS_VERSION}")).fetchall()
    lines += ["## Descartats avui", ""]
    lines += [f"- **{d[0]}**: {d[1]}" for d in discards] or ["Cap."]
    lines.append("")
    if meta.get("errors"):
        lines += ["## Errors de font", ""] + [f"- {e}" for e in meta["errors"]] + [""]
    if meta.get("sources"):
        lines += ["## Estat de les fonts", "",
                  "| Font | Peticions | Correctes | Errors | Nota |", "|---|---|---|---|---|"]
        for s in meta["sources"]:
            lines.append(f"| {s['source']} | {s['requests']} | {s['ok']} | {s['errors']} | {s.get('note','')} |")
        lines.append("")
    if meta.get("notes"):
        lines += ["## Limitacions d'avui", ""] + [f"- {n}" for n in meta["notes"]] + [""]
    return "\n".join(lines)


def write(conn: sqlite3.Connection, as_of: str, out_dir: str | Path = "reports", **kw) -> Path:
    """Escriu l'informe. Si ja n'hi havia un de diferent, el conserva com a `.vN.md`.
    Registra a `alerts_shown` quines alertes conté el fitxer que veu l'usuari."""
    from datetime import datetime, timezone
    from .alerts import ALERTS_VERSION
    out = Path(out_dir) / f"radar-{as_of}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    text = build(conn, as_of, **kw)
    if out.exists() and out.read_text(encoding="utf-8") != text:
        n = 1
        while (old := out.with_name(f"radar-{as_of}.v{n}.md")).exists():
            n += 1
        out.rename(old)
    out.write_text(text, encoding="utf-8")
    shown_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with conn:
        for (aid,) in conn.execute("SELECT alert_id FROM alerts WHERE as_of=? AND rules_version LIKE ?",
                                   (as_of, f"%/{ALERTS_VERSION}")).fetchall():
            conn.execute("INSERT OR IGNORE INTO alerts_shown VALUES (?,?,?,?)",
                         (aid, shown_at, str(out), ALERTS_VERSION))
    return out


def dumps_meta(meta: dict) -> str:
    return json.dumps(meta, ensure_ascii=False, indent=1)
