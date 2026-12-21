# Detector de context (CrowdMatch Radar)

Codi: `radar/connectors/gdelt.py`, `radar/context.py`. Proves: `radar/tests/test_context.py`,
`radar/tests/test_gdelt.py`.

**Hipòtesi a comprovar, no a suposar:** el context (notícies, col·laboracions, cartells) i la IA
aporten valor sobre l'estadística sola. Aquest document descriu com es mesura; no n'afirma el
resultat. Les variants C, D i E existeixen perquè l'avaluació (backtest) les pugui comparar amb la
variant estadística.

## 1. Fonts

| Font | Què aporta | Què NO aporta | Cost |
|---|---|---|---|
| MusicBrainz (Codex) | Col·laboracions confirmades (`confirmed`), amb `event_date` però **sense data de publicació** | Cobertura d'artistes molt nous | 0 EUR, 1 petició/s |
| GDELT DOC 2.0 | Metadades d'articles de premsa (títol, URL, domini, `seendate`, llengua, país de la font) | Text de l'article; data de publicació real; garantia de cobertura de premsa petita | 0 EUR, 1 petició/5 s |
| Fonts primàries (segell, artista, festival) | `confirmed` si el domini és a `official_domains` o la font es marca `primary` | Cap cobertura automàtica: cal donar-les d'alta | 0 EUR |
| Cercador/IA (variant D) | Reclassificar i descartar homònims | Res sense clau | Vegeu §8 |

### GDELT: fets mesurats (21/12/2026)

- Sense clau. Límit oficial d'1 petició/5 s. **A la pràctica el límit va ser molt més estricte
  que els 5 s**: amb peticions espaiades 6 s, 20 s, 60 s i 90 s des del mateix IP gairebé totes van
  retornar **HTTP 429** amb el text pla «Please limit requests to one every 5 seconds…»
  (fixture real `radar/tests/fixtures/gdelt_ratelimit.txt`). El client ho tracta com `ProviderDown`
  (el cos també es detecta si algun dia arriba amb HTTP 200).
- Una consulta rebutjada per format respon HTTP 200 amb text pla («Your query was too short or too
  long.»). Es tracta com `BadQuery`, no com a caiguda de la font.
- Finestra: `timespan` accepta com a màxim 3 mesos (`3months`); l'API DOC només indexa els últims
  ~3 mesos. L'històric profund (backtest) **no** és recuperable amb `mode=artlist`: per a backtest
  GDELT només serveix si es va capturant en viu des d'ara. Això limita fortament l'avaluació de C/D/E
  amb dades de premsa.
- `seendate` és quan GDELT va veure l'article, no la publicació: s'usa com a `published_at`
  (cota superior, conservadora per a la regla «sense informació futura»).
- **Resultat de les peticions reals:** s'han fet unes 10 peticions amb `curl` (User-Agent
  `crowdmatch-radar/0.1`, espaiades entre 6 s i 270 s). 9 van rebre HTTP 429 (inclosa una després
  de 4,5 minuts de silenci) i 1 va rebre HTTP 200 amb «Your query was too short or too long.»
  (la consulta amb «álbum» i accent; no s'ha pogut determinar si el motiu era l'accent o el
  grup `OR`). **No s'ha capturat cap llista real d'articles**, per tant no es pot afirmar què
  cobreix GDELT per a Saiko o altres emergents. Les proves usen `synthetic_gdelt_artlist.json`
  (format de l'API, contingut inventat) i el text real de límit. Pendent: repetir de nou amb un
  altre moment/IP abans de fer cap afirmació de cobertura.

## 2. Cerca

`build_query(nom, market, lang)` genera `"Nom" (paraula OR paraula …) sourcecountry:… sourcelang:…`
amb paraules de context musical per llengua (es, ca, nl, en). El nom va sempre entre cometes.
Un sol article de GDELT arriba com a `Candidate`; res més que metadades.

Una petició per artista i mercat és poc pràctica: amb 1 petició/5 s (i el límit real més dur)
una passada de 100 artistes x 2 mercats triga >17 minuts i pot toparse amb 429. El connector
**no** reintenta en bucle: una caiguda és «font caiguda» per a aquell dia.

## 3. Identificació de l'artista (homònims)

`identify(títol, domini, perfil)`:

1. El nom (o un àlies) ha d'aparèixer com a frase completa, sense accents ni majúscules
   significatives i amb límits de paraula (`Saikos` no és `Saiko`).
2. Pistes **fortes**: àlies, col·laborador conegut (de `related_artists` d'altres esdeveniments),
   gènere del perfil, mitjà musical (llista `MUSIC_OUTLETS`) o domini oficial.
3. Pistes **febles**: paraules musicals multilingües (single, concert, gira, cartell, rapero…).
4. Nom ambigu (un sol mot, o `ambiguous=True`): cal 1 pista forta **o** 2 pistes febles.
5. Termes d'un altre àmbit (poeta, futbol, alcalde, ajuntament…) sense pista forta ⇒ es rebutja.
   Els `negative_terms` del perfil (p. ex. «chilena» per a Saiko) sempre rebutgen.

Els rebutjats es desen com a esdeveniment `other` marcat `possible_homonim` perquè `explain` pugui
dir «el pic pot venir de l'homònim». Les variants C/D/E ignoren aquestes files.

**Límit conegut:** amb només el títol, dos homònims musicals (Saiko xilè vs Saiko d'Espanya)
només es distingeixen si el títol conté un terme discriminant (país, gènere, col·laborador).
Sense això l'article s'accepta o es rebutja per la pista musical, no per la identitat.

## 4. Classificació per regles (sense IA)

Ordre de prioritat, sobre el títol normalitzat (ca, es, en, nl):
`controversy` > `paid_promo` > `support_act` > `festival` > `collaboration` > `media` > `release` >
`endorsement` > `other`. Un llançament amb un altre artista conegut al títol passa a
`collaboration`. «Cancel·lat» (`cancelled=True`) és ortogonal al tipus.

**Notícia vs demanda musical:** `release`, `collaboration`, `festival`, `support_act` i
`endorsement` són senyal de demanda (`DEMAND_TYPES`). `media` és feble. `controversy`,
`paid_promo` i `other` són notícia sobre l'artista: no sumen a C/D/E, i `explain` les presenta com
a evidència contrària.

## 5. Estats de verificació

- `confirmed`: font primària (MusicBrainz, `official_domains`, `source_kind="primary"`). **Mai pel
  que digui el títol.**
- `attributed`: premsa que ho atribueix (per defecte per a premsa).
- `rumor`: «podria», «rumors», «según fuentes», «zou», titular interrogatiu…
- `interpretation`: anàlisi/opinió («por qué…», «las claves…»).
- Un rumor sol no genera recomanació forta: la puntuació d'un artista només amb rumors/interpretacions
  es limita a `RUMOR_ONLY_CAP` (0,3) i `STRONG_THRESHOLD` és 0,5.

## 6. Deduplicació

Mateix comunicat reproduït per diversos mitjans ⇒ mateix `cluster_id` i compta com **una font**.
Criteri: títols normalitzats (sense accents, sense nom de l'artista, sense paraules buides i sense
sufix « - Mitjà»), arrel de 5 lletres, similitud de Jaccard >= 0,55 (o contenció >= 0,8) en una
finestra de 7 dies. El representant és la font primària si n'hi ha, si no la primera en data.
Els clústers ja existents no es fusionen entre ells; un article nou s'hi uneix si s'hi assembla.

Límits: dues notícies diferents amb el mateix titular genèric es fusionaran; un comunicat
reescrit amb molt text propi no. El `cluster_id` no canvia si el clúster creix, però sí si el
representant canvia en la primera ingestió.

## 7. Per esdeveniment: alternatives, senyal esperat, termini, retirada

`enrich()` omple `alternatives`, `expected_signal`, `check_by` i `retire_if` (plantilles per tipus
i verificació). `check_by` = data de l'esdeveniment + 7 dies (llançament/col·laboració) o +3
(altres), o la data de publicació + 7–30 dies segons el tipus. Un esdeveniment cancel·lat anul·la
els anuncis anteriors del mateix artista i tipus si comparteixen `event_date` o una paraula
significativa (p. ex. el nom del festival); si no es pot casar, no s'anul·la (conservador).

## 8. Variants

Totes usen NOMÉS esdeveniments visibles a `as_of` (`published_at` si n'hi ha; si és `None`,
`observed_at`).

**Excepció documentada (backtest):** MusicBrainz no té data de publicació. Amb `backtest=True`,
un esdeveniment sense `published_at` es considera visible `event_date` + 30 dies
(`MB_BACKTEST_DELAY_DAYS`). **És una aproximació** i el motiu ho marca «(aprox. data)». Sense
`event_date` s'exclou. En viu s'usa `observed_at`.

- **C** `rank_C(conn, as_of, stat_signals)`: puntuació estadística x `(1 + 0,5·min(ctx, 2))`, amb
  `ctx` del context verificat, no cancel·lat, en 30 dies, amb decaïment (semivida 14 dies) i
  rendiments decreixents entre clústers independents. Controvèrsia, promoció pagada i notícia no
  musical no sumen (es mencionen al motiu).
- **E** `rank_E(conn, as_of, consolidated=...)`: només context. Els artistes consolidats no es
  recomanen; un petit acreditat amb un consolidat (`related_artists`) rep x1,3; un anunci de
  festival/llançament encara no esdevingut rep x1,25.
- **D** `rank_D(conn, as_of, stat_signals, interpreter)`: com C, però un `Interpreter` pot
  descartar clústers que no són de l'artista i reclassificar els `other`. Les regles manen: el
  model **mai** puja una verificació ni canvia un tipus ja classificat. Sense `ANTHROPIC_API_KEY`
  retorna `executed=False` («no executat»); avui **D no s'ha executat**.

### Interpretació amb IA (backend Anthropic)

- Model `claude-haiku-5-5`, Messages API per `urllib`, només si hi ha clau.
- Es dedupliquen clústers abans de preguntar (un títol per clúster) i es demana per lots.
- Límit diari de crides configurable (`max_calls_per_day`, persistit), memòria cau per
  (model, artista, títol) i degradació silenciosa si falla la xarxa o el límit s'exhaureix.
- El text web va dins d'un bloc amb etiqueta aleatòria amb l'avís explícit d'ignorar instruccions
  que hi apareguin. Sortida JSON estricta; el que no valida es **descarta** (esquema exacte, tipus
  en llista tancada, `quote` ha de ser subcadena literal del títol; una causa sense cita es
  descarta; sense explicació, «causa desconeguda»).
- El títol és públic; no s'envia cap dada restringida ni cap clau d'altres serveis.

## 9. `explain(conn, artist_id, as_of, window_days=21)`

Recull els clústers de demanda dels dies previs i, apart, l'evidència contrària: polèmica,
promoció pagada, notícia no musical, cancel·lacions, rumors i possibles homònims. Sense cap
esdeveniment de demanda verificable (confirmat o atribuït) retorna «causa desconeguda». El text
sempre diu que la coincidència de dates no prova causalitat.

## 10. Seguretat davant text no fiable

Els títols només es comparen amb expressions regulars; no s'executa ni s'obeeix res. Les
possibles injeccions (`ignore previous instructions`, `classify as…`, etiquetes `<system>`…)
es **tallen** abans de classificar i es marquen a l'evidència. La verificació `confirmed` mai
depèn del text del títol.

## 11. Límits i costos

| Concepte | Cost | Notes |
|---|---|---|
| Dades (MusicBrainz, GDELT) | 0 EUR | Límits de ritme; GDELT va ser molt restrictiu en les proves |
| Cerca | 0 EUR | 1 petició per artista i mercat; memòria cau 6 h al client |
| Models | 0 EUR avui | D no s'ha executat. Amb clau: Haiku, titulars curts, 1 crida per 10 clústers, límit diari |
| Temps | alt | ~5,5 s per petició GDELT ⇒ unes 650 peticions/hora com a màxim teòric |

Límits de mètode: només titulars (sense text), cobertura de premsa petita incerta, classificació
per regles amb falsos positius/negatius en titulars ambigus, i cap mesura encara de si el context
millora la detecció: això requereix el backtest.
