# Pilot voluntari de vendes de sala

El pilot proposa treballar amb una sala de Girona, Sabadell o Barcelona. El Radar fa servir els recomptes agregats per trobar nits comparables i mesurar quins artistes tenen dades de vendes disponibles. El tractament es fa en local, en una base SQLite. Les dades rebudes i els resultats del pilot es queden en local i no es comparteixen amb tercers ni es pugen al repositori.

## Com preparar el CSV

1. Copieu la [plantilla](plantilla_vendes_sala.csv). Podeu esborrar la fila `EXEMPLE`. L'importador també l'ignora si hi deixeu `EXEMPLE` a `event_id` o a `notes`.
2. Escriviu una fila per artista i esdeveniment. Repetiu el mateix `event_id` i les mateixes dades de l'esdeveniment a totes les files del cartell. Les xifres de venda són de tota la nit. Per corregir una nit, feu servir el mateix identificador i el mateix nom d'artista.
3. Deseu un CSV UTF-8 separat per comes, amb la capçalera de la plantilla. Les dues columnes de caixet es poden ometre. Escriviu els imports en euros amb punt decimal i els recomptes amb enters no negatius. Deixeu buits els valors desconeguts i reserveu el `0` per als zeros confirmats.
4. Reviseu el fitxer abans de lliurar-lo. Envieu només agregats de vendes i les metadades de les actuacions indicades a la plantilla. No hi poseu dades de compradors, noms de persones que no siguin artistes, correus, telèfons, adreces, identificadors de comandes o tiquets, llistes de convidats ni exportacions detallades de la ticketera. Aquesta regla també s'aplica al text lliure de `notes`. L'importador rebutja columnes desconegudes i capçaleres que indiquen possibles dades personals.

Per anonimitzar la sala, substituïu-ne el nom per un codi estable com `SALA-01` i useu identificadors opacs com `SALA-01-0001`. Guardeu la correspondència entre codi i nom només a la sala. Eviteu incloure el nom real en notes, etiquetes o noms de fitxer. La combinació de ciutat, data i cartell pot permetre reconèixer la sala.

## Definició dels camps

| Camp | Definició |
|---|---|
| `event_id` | Identificador obligatori i estable de l'esdeveniment, únic a la base del pilot. Repetiu-lo per a cada artista de la mateixa nit. |
| `ciutat` | Municipi on se celebra l'esdeveniment. Al pilot, feu servir `Girona`, `Sabadell` o `Barcelona`. |
| `sala` | Nom de la sala o codi estable acordat amb la sala. |
| `data_event` | Data local de l'esdeveniment en format `AAAA-MM-DD`. En una cancel·lació, indiqueu la data que estava prevista. |
| `dia_setmana` | Dia local de `data_event` en català, de `dilluns` a `diumenge`. |
| `genere` | Gènere principal de la nit. Feu servir la mateixa etiqueta i grafia per al mateix gènere. |
| `aforament_comercial` | Nombre de places que es van posar a la venda per a aquella configuració de sala. |
| `preu_anticipada_eur` | Preu general d'una entrada anticipada vigent a l'obertura de vendes, inclosos els càrrecs obligatoris. |
| `preu_taquilla_eur` | Preu general d'una entrada a taquilla, inclosos els càrrecs obligatoris. |
| `artista` | Nom artístic obligatori de l'actuació d'aquesta fila. Incloeu una sola fila per nom artístic i esdeveniment. |
| `rol` | Paper de l'artista al cartell. Useu `cap_cartell`, `coprotagonista`, `teloner`, `dj_resident` o `altres`. |
| `n_artistes_cartell` | Nombre total d'actuacions artístiques anunciades al cartell. Compteu cada banda o projecte com una actuació. Repetiu el mateix recompte a totes les files de la nit. Si el reviseu, incloeu totes les files que ja s'hagin importat per a aquella nit. |
| `data_inici_venda` | Primera data local de venda al públic, en format `AAAA-MM-DD`. |
| `entrades_d28` | Entrades de pagament venudes acumulades fins al final del dia local que cau 28 dies naturals abans de `data_event`. |
| `entrades_d14` | Mateix recompte acumulat fins al final del dia local que cau 14 dies naturals abans. |
| `entrades_d7` | Mateix recompte acumulat fins al final del dia local que cau 7 dies naturals abans. |
| `entrades_total_final` | Total acumulat d'entrades de pagament venudes fins al tancament de vendes, inclosa la taquilla. |
| `invitacions` | Total final d'entrades gratuïtes emeses com a invitació. |
| `devolucions_cancel·lacions` | Total d'entrades de pagament retornades o anul·lades fins al tancament de la liquidació. Compteu cada entrada afectada una vegada. |
| `esdeveniment_cancelat` | `si` si es va cancel·lar i `no` si es va celebrar. |
| `caixet_eur` | Opcional. Import pressupostat per a l'actuació de l'artista de la fila, abans d'IVA. |
| `data_pressupost_caixet` | Opcional. Data en què es va fer el pressupost d'aquest caixet, en format `AAAA-MM-DD`. |
| `publicitat_pagada` | `si` si es va pagar publicitat per a l'esdeveniment, `no` si es confirma que no se'n va pagar i `desconegut` si consta explícitament com a desconegut. |
| `notes` | Context breu opcional sense dades personals. Es pot fer servir per marcar una fila d'exemple o sintètica. El text lliure no es desa a SQLite. |

Els recomptes `entrades_d28`, `entrades_d14`, `entrades_d7` i `entrades_total_final` són vendes brutes acumulades, sense invitacions i abans de restar devolucions. Si un tall cau abans de l'inici de venda o no hi ha captura fiable, deixeu-lo buit. Si l'esdeveniment es va cancel·lar, podeu indicar la venda bruta fins al tancament i les devolucions a la columna corresponent. Entre els recomptes coneguts s'ha de complir `d28 ≤ d14 ≤ d7 ≤ total`. Si consten el total i l'aforament, el total pot superar l'aforament fins a un **5 %**, arrodonit a la baixa en entrades senceres, per admetre revendes de places alliberades.

## Prova local amb dades sintètiques

Des de l'arrel del repositori, executeu aquest exemple amb Python 3.12. La base de prova és en memòria.

```python
from radar.db import connect
from radar.venues import comparable_nights, import_csv

conn = connect(":memory:")
print(import_csv(conn, "pilot/exemple_sintetic_vendes.csv",
                 source_label="SINTÈTIC", synthetic=True))
print(comparable_nights(conn, "SINT-01"))
conn.close()
```

La [mostra sintètica](exemple_sintetic_vendes.csv) té sales codificades i artistes inventats. L'import demana `synthetic=True` si alguna fila porta la marca `SINTÈTIC` a `notes`. Amb un CSV autoritzat de la sala, l'operador farà servir la connexió local de `radar.db.connect`, una etiqueta de font acordada i `synthetic=False`. L'import desa les xifres i les metadades estructurades. Cada registre d'esdeveniment o d'artista que canvia compta com una revisió. Una reimportació conserva les files absents del nou CSV.

`link_artists` enllaça només les coincidències de nom úniques després de normalitzar accents i majúscules. Les nits comparables comparteixen ciutat, sala, dia de la setmana, gènere i tipus de cartell (individual o múltiple). S'empra el preu anticipat quan és conegut i el de taquilla quan falta l'anticipat, amb una banda inclusiva del ±25 %. Les referències exclouen la mateixa nit i les nits sense celebració confirmada. Les medianes fan servir només els valors coneguts i s'avisa si hi ha menys de tres nits comparables o si alguna mediana té menys de tres observacions. Són referències descriptives i poden incloure dates posteriors a la nit consultada. Les nits sintètiques es comparen entre elles. La cobertura compta artistes enllaçats amb alguna xifra de vendes coneguda d'una nit celebrada i exclou les dades sintètiques per defecte.
