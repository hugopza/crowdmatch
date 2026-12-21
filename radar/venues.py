"""Importació local de vendes agregades del pilot voluntari de sales."""

from __future__ import annotations

import csv
import re
import sqlite3
import unicodedata
from collections import defaultdict
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime
from math import isfinite
from pathlib import Path
from statistics import median

_EVENT_COLUMNS = {
    "event_id": "event_id",
    "ciutat": "ciutat",
    "sala": "sala",
    "data_event": "data_event",
    "dia_setmana": "dia_setmana",
    "genere": "genere",
    "aforament_comercial": "aforament",
    "preu_anticipada_eur": "preu_anticipada",
    "preu_taquilla_eur": "preu_taquilla",
    "data_inici_venda": "data_inici_venda",
    "entrades_d28": "entrades_d28",
    "entrades_d14": "entrades_d14",
    "entrades_d7": "entrades_d7",
    "entrades_total_final": "entrades_total",
    "invitacions": "invitacions",
    "devolucions_cancel·lacions": "devolucions",
    "esdeveniment_cancelat": "cancelat",
    "publicitat_pagada": "publicitat",
}
_ARTIST_COLUMNS = ("artista", "rol", "n_artistes_cartell", "caixet_eur",
                   "data_pressupost_caixet")
_HEADERS = set(_EVENT_COLUMNS) | set(_ARTIST_COLUMNS) | {"notes"}
_OPTIONAL_HEADERS = {"caixet_eur", "data_pressupost_caixet"}
_ROLES = {"cap_cartell", "coprotagonista", "teloner", "dj_resident", "altres"}
_DAYS = ("dilluns", "dimarts", "dimecres", "dijous", "divendres", "dissabte",
         "diumenge")
_SALES = ("entrades_d28", "entrades_d14", "entrades_d7", "entrades_total_final")
_CAPACITY_MARGIN_PERCENT = 5

_SCHEMA = (
    """CREATE TABLE IF NOT EXISTS venue_events (
        event_id TEXT PRIMARY KEY NOT NULL,
        ciutat TEXT, sala TEXT, data_event TEXT, dia_setmana TEXT, genere TEXT,
        aforament INTEGER, preu_anticipada REAL, preu_taquilla REAL,
        data_inici_venda TEXT, entrades_d28 INTEGER, entrades_d14 INTEGER,
        entrades_d7 INTEGER, entrades_total INTEGER, invitacions INTEGER,
        devolucions INTEGER, cancelat INTEGER, publicitat TEXT,
        font TEXT NOT NULL, importat_at TEXT NOT NULL, synthetic INTEGER NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS venue_event_artists (
        event_id TEXT NOT NULL REFERENCES venue_events(event_id),
        artista TEXT NOT NULL,
        artist_id TEXT REFERENCES artists(artist_id),
        rol TEXT, n_artistes_cartell INTEGER, caixet_eur REAL,
        data_pressupost_caixet TEXT,
        PRIMARY KEY (event_id, artista)
    )""",
)


@dataclass(frozen=True)
class ImportReport:
    events_inserted: int
    events_revised: int
    artists_inserted: int
    artists_revised: int
    examples_ignored: int


@dataclass(frozen=True)
class ComparableNight:
    event_id: str
    data_event: str | None
    preu: float
    entrades_total: int | None
    entrades_d7: int | None


@dataclass(frozen=True)
class ComparableNights:
    nights: tuple[ComparableNight, ...] = ()
    median_entrades_total: float | None = None
    median_entrades_d7: float | None = None
    warning: str | None = None


def _normalized(value: str) -> str:
    return "".join(char for char in unicodedata.normalize("NFD", value.lower())
                   if not unicodedata.combining(char))


def _validate_headers(headers: list[str]) -> None:
    for header in set(headers) - _HEADERS:
        normalized = re.sub(r"[^a-z0-9]", "", _normalized(header))
        if (normalized in {"nom", "name", "nombre", "idclient", "idcustomer"}
                or any(word in normalized for word in (
                    "email", "mail", "correu", "telefon", "phone", "movil",
                    "mobil", "comprador", "buyer", "customer", "client", "cognom",
                    "apellido", "surname", "firstname", "lastname", "dni", "passaport",
                    "passport", "adreca", "address", "contact",
                ))):
            raise ValueError("El CSV conté una columna de possibles dades personals.")
    if set(headers) - _HEADERS:
        raise ValueError("El CSV conté columnes desconegudes.")
    if len(set(headers)) != len(headers):
        raise ValueError("El CSV conté columnes duplicades.")
    if _HEADERS - _OPTIONAL_HEADERS - set(headers):
        raise ValueError("Falten columnes obligatòries de la plantilla.")


def _parse_row(raw: dict[str, str], line: int) -> tuple[dict, dict]:
    row = {key: value.strip() or None for key, value in raw.items()}
    try:
        _validate_row(row)
    except ValueError as exc:
        raise ValueError(f"Fila {line} del CSV. {exc}") from exc
    event = {target: row[source] for source, target in _EVENT_COLUMNS.items()}
    artist = {"event_id": row["event_id"], **{key: row.get(key) for key in _ARTIST_COLUMNS}}
    return event, artist


def _validate_row(row: dict) -> None:
    for key in ("event_id", "artista"):
        if row[key] is None:
            raise ValueError(f"Cal informar {key}.")
    for key in ("data_event", "data_inici_venda", "data_pressupost_caixet"):
        value = row.get(key)
        if value is not None:
            try:
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
                    raise ValueError
                date.fromisoformat(value)
            except ValueError:
                raise ValueError(f"{key} ha de ser una data vàlida AAAA-MM-DD.") from None
    if row["dia_setmana"] is not None:
        day = row["dia_setmana"].lower()
        if day not in _DAYS or (row["data_event"] and
                               day != _DAYS[date.fromisoformat(row["data_event"]).weekday()]):
            raise ValueError("dia_setmana ha de ser un dia vàlid i coherent amb data_event.")
        row["dia_setmana"] = day
    if row["data_inici_venda"] and row["data_event"] and row["data_inici_venda"] > row["data_event"]:
        raise ValueError("data_inici_venda ha de ser igual o anterior a data_event.")

    for key, choices in (
        ("rol", _ROLES),
        ("esdeveniment_cancelat", {"si", "no"}),
        ("publicitat_pagada", {"si", "no", "desconegut"}),
    ):
        if row[key] is not None and row[key] not in choices:
            raise ValueError(f"Valor no admès a {key}.")
    row["esdeveniment_cancelat"] = {"si": 1, "no": 0, None: None}[row["esdeveniment_cancelat"]]

    for key in (*_SALES, "aforament_comercial", "invitacions", "devolucions_cancel·lacions",
                "n_artistes_cartell"):
        value = row[key]
        if value is not None:
            if not re.fullmatch(r"[0-9]+", value) or int(value) > 2**63 - 1:
                raise ValueError(f"{key} ha de ser un enter no negatiu admès per SQLite.")
            row[key] = int(value)
    if row["n_artistes_cartell"] == 0:
        raise ValueError("n_artistes_cartell ha de ser com a mínim 1.")
    for key in ("preu_anticipada_eur", "preu_taquilla_eur", "caixet_eur"):
        value = row.get(key)
        if value is not None:
            if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", value) or not isfinite(float(value)):
                raise ValueError(f"{key} ha de ser un import no negatiu amb punt decimal.")
            row[key] = float(value)

    sales = [row[key] for key in _SALES if row[key] is not None]
    if sales != sorted(sales):
        raise ValueError("Cal respectar l'ordre d28 <= d14 <= d7 <= total.")
    capacity, total = row["aforament_comercial"], row["entrades_total_final"]
    if capacity is not None and total is not None:
        if total > capacity + capacity * _CAPACITY_MARGIN_PERCENT // 100:
            raise ValueError("El total supera l'aforament comercial més el marge del 5 %.")


def _read_csv(path: str | Path, *, synthetic: bool) -> tuple[dict, dict, int]:
    events, artists = {}, {}
    examples = 0
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        try:
            headers = next(reader, [])
            _validate_headers(headers)
            for values in reader:
                if not values:
                    continue
                if len(values) != len(headers):
                    raise ValueError(f"Fila {reader.line_num} amb un nombre de camps incorrecte.")
                raw = dict(zip(headers, values))
                if any(raw[key].strip() == "EXEMPLE" for key in ("event_id", "notes")):
                    examples += 1
                    continue
                if not synthetic and _normalized(raw["notes"].strip()) == "sintetic":
                    raise ValueError(f"Fila {reader.line_num} marcada com a sintètica.")
                event, artist = _parse_row(raw, reader.line_num)
                event_id = event["event_id"]
                if events.setdefault(event_id, event) != event:
                    raise ValueError(f"Fila {reader.line_num} amb dades d'esdeveniment contradictòries.")
                key = (event_id, artist["artista"])
                if artists.setdefault(key, artist) != artist:
                    raise ValueError(f"Fila {reader.line_num} amb dades d'artista contradictòries.")
        except csv.Error as exc:
            raise ValueError(f"CSV mal format a la línia {reader.line_num}.") from exc
    return events, artists, examples


@contextmanager
def _savepoint(conn: sqlite3.Connection):
    conn.execute("SAVEPOINT venues_write")
    try:
        yield
        conn.execute("RELEASE venues_write")
    except BaseException:
        conn.execute("ROLLBACK TO venues_write")
        conn.execute("RELEASE venues_write")
        raise


def _store(conn, table, keys, values) -> tuple[int, int]:
    columns = ", ".join(values)
    placeholders = ", ".join("?" for _ in values)
    conflict = ", ".join(keys)
    inserted = conn.execute(
        f"INSERT INTO {table} ({columns}) VALUES ({placeholders}) "
        f"ON CONFLICT ({conflict}) DO NOTHING",
        tuple(values.values()),
    ).rowcount
    if inserted:
        return 1, 0

    where = " AND ".join(f"{key} = ?" for key in keys)
    key_values = tuple(values[key] for key in keys)
    current = conn.execute(f"SELECT {columns} FROM {table} WHERE {where}", key_values).fetchone()
    old = dict(zip(values, current))
    if "synthetic" in values and old["synthetic"] != values["synthetic"]:
        raise ValueError("Un event_id existent no pot canviar entre sintètic i real.")
    changes = {key: value for key, value in values.items()
               if key != "importat_at" and value != old[key]}
    if not changes:
        return 0, 0
    if "importat_at" in values:
        changes["importat_at"] = values["importat_at"]
    assignments = ", ".join(f"{key} = ?" for key in changes)
    conn.execute(f"UPDATE {table} SET {assignments} WHERE {where}",
                 (*changes.values(), *key_values))
    return 0, 1


def import_csv(conn: sqlite3.Connection, path: str | Path, *, source_label: str,
               synthetic: bool) -> ImportReport:
    """Importa un CSV sencer o cap fila. Les revisions es compten per registre SQLite."""
    events, artists, examples = _read_csv(path, synthetic=synthetic)
    event_inserts = event_revisions = artist_inserts = artist_revisions = 0
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with _savepoint(conn):
        for statement in _SCHEMA:
            conn.execute(statement)
        for event in events.values():
            inserted, revised = _store(
                conn, "venue_events", ("event_id",),
                {**event, "font": source_label, "importat_at": now, "synthetic": int(synthetic)},
            )
            event_inserts += inserted
            event_revisions += revised
        for artist in artists.values():
            inserted, revised = _store(conn, "venue_event_artists", ("event_id", "artista"), artist)
            artist_inserts += inserted
            artist_revisions += revised
        for event_id in events:
            count, minimum, maximum = conn.execute(
                """SELECT COUNT(*), MIN(n_artistes_cartell), MAX(n_artistes_cartell)
                   FROM venue_event_artists WHERE event_id = ?""", (event_id,),
            ).fetchone()
            if minimum is not None and (minimum != maximum or maximum < count):
                raise ValueError("n_artistes_cartell en conflicte amb les files del cartell.")
    return ImportReport(event_inserts, event_revisions, artist_inserts, artist_revisions, examples)


def _has_events(conn: sqlite3.Connection) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'venue_events'"
    ).fetchone() is not None


def link_artists(conn: sqlite3.Connection) -> int:
    """Recalcula els enllaços i retorna el nombre actual de files enllaçades."""
    if not _has_events(conn):
        return 0
    with _savepoint(conn):
        candidates = defaultdict(list)
        for artist_id, name in conn.execute("SELECT artist_id, name FROM artists"):
            candidates[_normalized(name)].append(artist_id)
        links = []
        linked = 0
        for event_id, artist, current in conn.execute(
            "SELECT event_id, artista, artist_id FROM venue_event_artists"
        ):
            matches = candidates[_normalized(artist)]
            artist_id = matches[0] if len(matches) == 1 else None
            linked += artist_id is not None
            if artist_id != current:
                links.append((artist_id, event_id, artist))
        conn.executemany(
            "UPDATE venue_event_artists SET artist_id = ? WHERE event_id = ? AND artista = ?",
            links,
        )
    return linked


def comparable_nights(conn: sqlite3.Connection, event_id: str) -> ComparableNights:
    """Calcula referències descriptives amb esdeveniments del mateix tipus de cartell."""
    if not _has_events(conn):
        return ComparableNights(warning="Esdeveniment desconegut.")
    target = conn.execute(
        """SELECT ciutat, sala, dia_setmana, genere, COALESCE(preu_anticipada, preu_taquilla),
                  synthetic, cancelat, MAX(n_artistes_cartell)
           FROM venue_events JOIN venue_event_artists USING (event_id)
           WHERE event_id = ? GROUP BY event_id""", (event_id,),
    ).fetchone()
    if target is None:
        return ComparableNights(warning="Esdeveniment desconegut.")
    city, venue, day, genre, price, synthetic, cancelled, lineup = target
    if None in (city, venue, day, genre, price, lineup) or cancelled == 1:
        return ComparableNights(warning="Incertesa. Falten criteris o l'esdeveniment està cancel·lat.")

    nights = tuple(ComparableNight(*row) for row in conn.execute(
        """SELECT e.event_id, data_event, COALESCE(preu_anticipada, preu_taquilla) AS preu,
                  entrades_total, entrades_d7
           FROM venue_events AS e JOIN venue_event_artists USING (event_id)
           WHERE e.event_id <> ? AND ciutat = ? AND sala = ? AND dia_setmana = ? AND genere = ?
             AND synthetic = ? AND cancelat = 0
             AND COALESCE(preu_anticipada, preu_taquilla) BETWEEN ? AND ?
           GROUP BY e.event_id
           HAVING (MAX(n_artistes_cartell) = 1) = ?
           ORDER BY data_event, e.event_id""",
        (event_id, city, venue, day, genre, synthetic, price * 0.75, price * 1.25, lineup == 1),
    ))
    totals = [night.entrades_total for night in nights if night.entrades_total is not None]
    d7 = [night.entrades_d7 for night in nights if night.entrades_d7 is not None]
    warning = None
    if len(nights) < 3:
        warning = f"Incertesa alta. Hi ha menys de 3 nits comparables ({len(nights)})."
    elif min(len(totals), len(d7)) < 3:
        warning = "Incertesa alta. Alguna mediana es basa en menys de 3 nits amb vendes conegudes."
    return ComparableNights(nights, median(totals) if totals else None,
                            median(d7) if d7 else None, warning)


def artists_with_sales(conn: sqlite3.Connection, city: str, *,
                       include_synthetic: bool = False) -> set[str]:
    """Retorna artistes enllaçats amb alguna xifra de vendes en una nit no cancel·lada."""
    if not _has_events(conn):
        return set()
    return {row[0] for row in conn.execute(
        """SELECT DISTINCT artist_id
           FROM venue_events JOIN venue_event_artists USING (event_id)
           WHERE ciutat = ? COLLATE NOCASE AND artist_id IS NOT NULL AND cancelat = 0
             AND (synthetic = 0 OR ?)
             AND COALESCE(entrades_total, entrades_d7, entrades_d14, entrades_d28) IS NOT NULL""",
        (city, include_synthetic),
    )}
