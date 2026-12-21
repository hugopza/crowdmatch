# Validació del radar

Codi: [`radar/evaluate.py`](../radar/evaluate.py). Metodologia: [`metodologia.md`](metodologia.md).

## 1. Definició prèvia de «despuntar»

**Fixada el 2026-12-21, abans d'executar cap backtest amb dades reals** (`DEFINITION_VERSION =
"despuntar-2026-12-21"`). Qualsevol canvi posterior es documenta aquí amb data i nova versió, i els resultats
anteriors es mantenen.

Mesura **atenció pública a Wikipedia** (visites d'usuaris, `wikimedia/pageviews_user`) en una edició lingüística.
No és èxit musical ni vendes. La definició és la mateixa per a tots els artistes de l'univers, alertats o no.

Per a un parell (artista, edició) a la data T i l'horitzó h ∈ {30, 60, 90} dies:

- `base` = mitjana equilibrada per dia de la setmana dels 28 dies que acaben a T;
- `final` = la mateixa mitjana dels 28 dies que acaben a T+h (el nivell al final, no el màxim);
- **despunta** si es compleixen les tres condicions:
  1. **absoluta**: `final ≥ 100` visites/dia i `final − base ≥ 50`;
  2. **relativa**: `(final + 10) / (base + 10) ≥ 2`;
  3. **sostinguda**: almenys 3 de les 4 setmanes de la finestra final tenen mitjana ≥ `(base + 10)·1,5 − 10`.
- **Desconegut** (`None`) si `base` o `final` tenen menys del 60% de dies amb dada. Mai es compta com a negatiu.
- **Univers a T**: artistes amb data d'entrada ≤ T i base (amb les dades disponibles a T) ≤ 2.000 visites/dia.
  Per sobre, l'artista ja és «car» i no compta ni com a alerta ni com a oportunitat.
- **Horitzó principal: 60 dies.** 30 i 90 són secundaris (per veure si el senyal és precoç o tardà).
- **Antelació**: dies entre T i el primer dia en què la mitjana mòbil de 28 dies compleix 1 i 2.

Per què aquests llindars (hipòtesis, no calibrats amb dades):

- 100 visites/dia (≈ 3.000 al mes) separa un article consultat per un públic ampli d'un de nínxol; el guany de
  50/dia evita que un artista que ja era a 90 «despunti» per arribar a 100.
- Doblar en escala +10 evita que passar de 3 a 8 visites compti com a èxit.
- La condició sostinguda exclou per construcció el pic d'una notícia: l'etiqueta no premia els pics aïllats.
- El límit de 2.000/dia expressa «abans que siguin cars».

Limitació important: la mètrica d'entrada dels detectors A i B i la mètrica objectiu són la mateixa sèrie
(passat vs futur). Hi ha una relació mecànica: el creixement recent prediu en part el futur per simple inèrcia.
Per això la comparació clau no és «A encerta», sinó **lift sobre la taxa base** i **B/C/D/E contra A** amb el mateix
univers. Els artistes sense article a T no tenen etiqueta (desconegut): el backtest no pot mesurar el cas més
interessant (artistes encara massa petits per tenir article). Això es cobreix només de manera prospectiva.

## 2. Univers del backtest

El risc principal és triar artistes perquè avui són famosos. L'univers ha de ser **definible a cada data T** amb
informació que existia a T. `evaluate.backtest` rep `universe: {artist_id: data_entrada}` i no avalua cap artista
abans de la seva data d'entrada.

Proposta (l'orquestrador la construeix):

**U1 — Col·laboradors de llavors (MusicBrainz).** Llavors = artistes ja establerts **abans del període** (p. ex.
base > 2.000 visites/dia a la seva edició l'1 de gener de l'any anterior al període de disseny), triats per regla i
no a mà. Entren a l'univers tots els artistes acreditats en un llançament amb una llavor, amb data d'entrada = data
del primer llançament compartit (data de publicació a MusicBrainz, no la de l'edició).

**U2 — Banda de visites (Wikipedia).** Artistes amb article a la categoria de gènere i país corresponent, amb
article existent a T (primera dada ≤ T − 56 dies) i base dins de [20, 2.000] visites/dia a T. Data d'entrada = primera
data en què es compleix la condició.

Univers final = U1 ∪ U2; es reporta també per separat.

Biaixos que queden:

- **MusicBrainz s'edita retroactivament.** Els llançaments antics d'artistes que després van triomfar tenen més
  probabilitat d'haver estat introduïts. U1 sobrerepresenta els supervivents. Mitigació pendent: usar la data de
  creació de l'entitat a l'historial d'edicions de MusicBrainz si és accessible.
- **Les categories de Wikipedia són d'avui** i els articles d'artistes que no van triomfar s'esborren més. U2
  també sobrerepresenta supervivents.
- **Articles creats tard**: un artista que despunta i obté article després de T no té etiqueta. El backtest
  subestima les oportunitats perdudes.
- Ambdós biaixos **afavoreixen tots els detectors per igual** i inflen la precisió absoluta. La comparació entre
  variants i el lift són més robustos que les xifres absolutes.
- Cap artista s'afegeix a mà; noms com Quevedo, Saiko o Aitana només hi poden ser si la regla els hi posa a la data
  corresponent (i aleshores, sovint, ja estaran per sobre del límit de 2.000/dia).

## 3. Disseny del backtest A–E

- **Dates**: setmanals (`weekly_dates`). Període de **disseny** (per ajustar regles) i de **prova** (només
  s'informa). `evaluate.run` exigeix més de 90 dies entre el final del disseny i l'inici de la prova perquè cap
  etiqueta del disseny vegi dades de la prova.
- **Point-in-time**: a cada T, A i B usen `available_at <= T`. Les variants C/D/E es registren amb
  `register_variant(nom, rank)` (`rank(conn, as_of) -> [(artist_id, market, score, reason)]`) i, per defecte,
  reben una còpia de la base de dades sense res posterior a T (`point_in_time_copy`; els esdeveniments es daten amb
  `published_at`).
- **Mateix univers, dates i pressupost** per a totes: top-5 per setmana, una plaça per artista. Els mercats de país
  es mapen a l'edició (`ES→LANG:es`, `ES-CT→LANG:ca`, `NL→LANG:nl`, `GLOBAL→LANG:en`); és una aproximació.
- **Mètriques** (`backtest()[...]["variants"][v][h]`):
  - encerts / alertes amb etiqueta coneguda (numerador/denominador), i alertes desconegudes a part;
  - precisió amb IC de **bootstrap per blocs mòbils** de `ceil((h+28)/7)` setmanes; Wilson només com a referència
    ingènua (suposa independència i és massa estret);
  - **taxa base** (fracció de parells elegibles que despunten) i **lift** = precisió / taxa base. Un top-5 aleatori
    té lift 1;
  - falses alarmes per setmana; parells únics alertats que han despuntat (Wilson);
  - antelació (mediana, mínim, màxim en dies);
  - oportunitats perdudes = parells que han despuntat i no han estat mai alertats quan l'etiqueta era positiva;
  - cobertura per mercat (elegibles, amb etiqueta, positius, alertes, encerts).
- **Inclou casos sense èxit**: tot l'univers entra a la taxa base i a les oportunitats, no només els alertats.
- **Regla de decisió (prèvia)**: una variant supera A si, al període de prova i a 60 dies, té més encerts amb els
  mateixos 5 llocs i l'IC per blocs de la diferència de precisió no inclou 0. Si no, es considera no demostrat.
  Pendent d'implementar: IC per blocs de la diferència aparellada A vs X (ara es comparen els IC per separat).

## 4. Resultats

Execució del 2026-12-21 (`run.evaluate_all`, 300 rèpliques de bootstrap, pressupost de 5, llavor 0), després
d'aplicar les correccions 1 i 2 de la [revisió de Codex](revisio-codex.md). La definició de l'apartat 1 no s'ha
modificat després de veure aquesta taula. Codex va reproduir de manera independent les xifres de la primera
execució (vegeu la revisió).

Univers: 22 artistes amb sèrie de Wikipedia (19 de les 20 llavors i 3 col·laboradors descoberts el
2026-12-21). Entrada = primer dia amb dada. **És un estudi retrospectiu amb supervivents**: les llavors es van
triar el 2026 sabent qui va triomfar, i els col·laboradors s'han afegit retroactivament (Codex, troballa 3).
Període de disseny: 2021-01-04 → 2023-06-26 (130 setmanes) · Període de prova: 2024-01-01 → 2026-08-31 (140 setmanes).

Variants: C i E en mode **estricte** (només el que tenia data de publicació a T); C~ i E~ en mode
**retrospectiu aproximat** (crèdits de MusicBrainz visibles a `event_date` + 30 dies, amb biaix d'edició
retroactiva). D no s'ha executat (sense clau d'API).

| Període | Variant | h (dies) | Encerts / alertes conegudes | Precisió [IC blocs] | Taxa base | Lift | Falses alarmes/setmana | Parells únics encertats | Antelació mediana (dies) | Perdudes / positius |
|---|---|---|---|---|---|---|---|---|---|---|
<!-- RESULTATS -->
| disseny | A | 30 | 17/648 (+2 desc.) | 3% [1%–4%] | 2% | 1.18 | 4.85 | 9/32 | 15 | 11/20 |
| disseny | A | 60 | 25/648 (+2 desc.) | 4% [2%–7%] | 4% | 0.95 | 4.79 | 13/32 | 35 | 8/21 |
| disseny | A | 90 | 24/648 (+2 desc.) | 4% [2%–6%] | 5% | 0.73 | 4.80 | 10/32 | 65.00 | 14/24 |
| disseny | B | 30 | 23/650 (+0 desc.) | 4% [2%–5%] | 2% | 1.59 | 4.82 | 12/33 | 15 | 8/20 |
| disseny | B | 60 | 35/649 (+1 desc.) | 5% [2%–8%] | 4% | 1.32 | 4.72 | 13/33 | 37 | 8/21 |
| disseny | B | 90 | 27/646 (+4 desc.) | 4% [2%–7%] | 5% | 0.83 | 4.76 | 10/33 | 60 | 14/24 |
| disseny | C | 30 | 23/650 (+0 desc.) | 4% [2%–5%] | 2% | 1.59 | 4.82 | 12/33 | 15 | 8/20 |
| disseny | C | 60 | 35/649 (+1 desc.) | 5% [2%–8%] | 4% | 1.32 | 4.72 | 13/33 | 37 | 8/21 |
| disseny | C | 90 | 27/646 (+4 desc.) | 4% [2%–7%] | 5% | 0.83 | 4.76 | 10/33 | 60 | 14/24 |
| disseny | E | 30 | 0/0 (+0 desc.) | — [—] | 2% | — | 0.00 | 0/0 | — | 20/20 |
| disseny | E | 60 | 0/0 (+0 desc.) | — [—] | 4% | — | 0.00 | 0/0 | — | 21/21 |
| disseny | E | 90 | 0/0 (+0 desc.) | — [—] | 5% | — | 0.00 | 0/0 | — | 24/24 |
| disseny | C~ | 30 | 23/650 (+0 desc.) | 4% [2%–5%] | 2% | 1.59 | 4.82 | 12/33 | 15 | 8/20 |
| disseny | C~ | 60 | 35/649 (+1 desc.) | 5% [2%–8%] | 4% | 1.32 | 4.72 | 13/33 | 37 | 8/21 |
| disseny | C~ | 90 | 27/646 (+4 desc.) | 4% [2%–7%] | 5% | 0.83 | 4.76 | 10/33 | 60 | 14/24 |
| disseny | E~ | 30 | 6/272 (+324 desc.) | 2% [1%–5%] | 2% | 0.99 | 2.05 | 2/6 | 11.00 | 18/20 |
| disseny | E~ | 60 | 7/268 (+328 desc.) | 3% [0%–7%] | 4% | 0.64 | 2.01 | 1/6 | 26 | 20/21 |
| disseny | E~ | 90 | 11/264 (+332 desc.) | 4% [0%–10%] | 5% | 0.83 | 1.95 | 2/6 | 61 | 22/24 |
| prova | A | 30 | 11/700 (+0 desc.) | 2% [0%–2%] | 2% | 0.79 | 4.92 | 8/49 | 16 | 22/30 |
| prova | A | 60 | 17/700 (+0 desc.) | 2% [1%–3%] | 3% | 0.75 | 4.88 | 10/49 | 36 | 19/29 |
| prova | A | 90 | 16/700 (+0 desc.) | 2% [1%–3%] | 4% | 0.60 | 4.89 | 6/49 | 52.50 | 24/30 |
| prova | B | 30 | 15/700 (+0 desc.) | 2% [1%–3%] | 2% | 1.07 | 4.89 | 8/48 | 17 | 22/30 |
| prova | B | 60 | 24/700 (+0 desc.) | 3% [2%–5%] | 3% | 1.06 | 4.83 | 13/48 | 35.00 | 16/29 |
| prova | B | 90 | 35/700 (+0 desc.) | 5% [2%–7%] | 4% | 1.32 | 4.75 | 10/48 | 62 | 20/30 |
| prova | C | 30 | 15/700 (+0 desc.) | 2% [1%–3%] | 2% | 1.07 | 4.89 | 8/48 | 17 | 22/30 |
| prova | C | 60 | 24/700 (+0 desc.) | 3% [2%–5%] | 3% | 1.06 | 4.83 | 13/48 | 35.00 | 16/29 |
| prova | C | 90 | 35/700 (+0 desc.) | 5% [2%–7%] | 4% | 1.32 | 4.75 | 10/48 | 62 | 20/30 |
| prova | E | 30 | 0/0 (+0 desc.) | — [—] | 2% | — | 0.00 | 0/0 | — | 30/30 |
| prova | E | 60 | 0/0 (+0 desc.) | — [—] | 3% | — | 0.00 | 0/0 | — | 29/29 |
| prova | E | 90 | 0/0 (+0 desc.) | — [—] | 4% | — | 0.00 | 0/0 | — | 30/30 |
| prova | C~ | 30 | 15/700 (+0 desc.) | 2% [1%–3%] | 2% | 1.07 | 4.89 | 8/48 | 17 | 22/30 |
| prova | C~ | 60 | 25/700 (+0 desc.) | 4% [2%–5%] | 3% | 1.10 | 4.82 | 13/48 | 34 | 16/29 |
| prova | C~ | 90 | 36/700 (+0 desc.) | 5% [2%–8%] | 4% | 1.35 | 4.74 | 10/48 | 64.50 | 20/30 |
| prova | E~ | 30 | 8/532 (+137 desc.) | 2% [0%–2%] | 2% | 0.75 | 3.74 | 3/11 | 19.50 | 27/30 |
| prova | E~ | 60 | 15/532 (+137 desc.) | 3% [1%–4%] | 3% | 0.87 | 3.69 | 4/11 | 45 | 25/29 |
| prova | E~ | 90 | 22/532 (+137 desc.) | 4% [2%–5%] | 4% | 1.09 | 3.64 | 5/11 | 68.00 | 25/30 |
<!-- /RESULTATS -->

Cobertura per mercat: només lectors de Wikipedia en `es`, `ca`, `nl` i `en`. Cap dada per país ni per ciutat.

### Lectura

1. **Cap variant supera la taxa base amb l'interval.** A l'horitzó principal (60 dies, prova): A 17/700 (lift
   0,75), B 24/700 (1,06), C 24/700 (1,06), C~ 25/700 (1,10), E~ 15/532 (0,87). Tots els intervals inclouen la
   taxa base del 3 %. Segons la regla de decisió prèvia, cap millora està demostrada.
2. **B és la millor estimació puntual, però no està demostrada.** Codex va fer un contrast aparellat exploratori:
   A queda per sota de l'atzar ([−2,3, −0,1] punts) i B és compatible amb zero ([−1,2, +1,3]). Amb un pressupost
   de 3, l'avantatge de B desapareix.
3. **El context no aporta res mesurable avui.** En mode estricte no hi ha cap esdeveniment visible al passat (tots
   s'han recollit avui), de manera que C = B per construcció. En mode aproximat, C~ només afegeix 1 encert sobre
   700 alertes.
4. **E~ assenyala sovint artistes sense article.** 324 de les seves alertes del període de disseny i 137 del de
   prova no es poden avaluar: Wikipedia encara no tenia sèrie de l'artista. És coherent amb la hipòtesi que el
   context veu abans, però **amb aquesta mètrica no es pot validar**.
5. **La IA (D) no s'ha pogut provar.** Com que C no millora B, segons el criteri pactat la IA queda, de moment,
   només per redactar o resumir.
6. **Wikipedia arriba tard als emergents.** L'article en castellà de Quevedo comença el 2022-07-06, el dia del
   seu salt, i la primera setmana «positiva» és la del 2022-11-28. Judeline té article des del 2023-10, Saiko
   des del 2021-11 i Beny Jr des del 2021-08. La mètrica objectiu no veu la fase en què l'artista encara és
   barat.

### Coll d'ampolla i prova següent

El coll d'ampolla no és el detector: és la **mètrica**. Sense una sèrie gratuïta i permesa d'escoltes per país
o ciutat que existeixi abans que l'artista tingui article, no es pot mesurar «avisar amb setmanes
d'antelació». Les proves que podrien canviar la decisió són:

1. **Registre prospectiu** (gratuït, ja actiu): 26 setmanes de prediccions congelades. Respon si B i E encerten en
   temps real, sense el biaix de supervivents.
2. **Un mes de Chartmetric o Soundcharts** (40–50 USD): repetir l'experiment amb oients per ciutat dels mateixos
   artistes i comparar-ho amb Wikipedia. Si les sèries de streaming anticipen Wikipedia unes setmanes, es
   demostraria que el radar necessita aquesta font.

## 5. Pla prospectiu

Per al que no té història (Deezer `fans`, artistes sense article, esdeveniments de context):

1. Des del 2026-12-22, cada dia `evaluate.prospective_log(conn, avui)` desa els senyals de totes les variants a
   `signals` amb `RULES_VERSION` i la posició al top-5 (`features["top_rank"]`). És idempotent.
2. **Congelar** `RULES_VERSION` durant el període d'avaluació. Una regla nova és una versió nova que comença de zero.
3. Cada setmana, `evaluate.score_prospective(conn, avui, 60)` avalua les prediccions amb l'horitzó vençut
   (encerts/coneguts i Wilson per variant i versió).
4. Cap conclusió abans de 26 setmanes de registre amb horitzó vençut (és a dir, no abans de finals d'agost de 2027
   per a h = 60). Fins aleshores, les alertes es presenten com a hipòtesis per investigar, no com a prediccions
   validades.
5. Deezer i les fonts sense història només s'avaluen per aquesta via: el backtest no les pot cobrir.
