# CrowdMatch Radar: fonts per al pilot (tendència + demanda local)

Data de consulta: 2026-12-21. Agent de fonts. Complementa `docs/fonts.md` (no el repeteix). Extreu documentació i proves d'accés; **no és assessorament jurídic**; la interpretació de drets és de l'orquestrador.

Etiquetes: **[DOC]** llegit a la documentació; **[ACCÉS PROVAT]** la petició respon; **[DADA OBTINGUDA]** he obtingut la dada concreta; **[NO VERIFICAT]**.
User-Agent de totes les proves: `crowdmatch-radar/0.1 (personal, non-commercial research)` (sense contacte; MusicBrainz i Wikimedia en demanen). Una petició per lloc (més 1–3 d'URL de detall); cap scraping massiu; cap bloqueig eludit. Les respostes descarregades eren a la carpeta temporal, no al repositori.

---

## 1. Audiència per ciutat: Chartmetric vs Soundcharts

### 1a. Chartmetric
- URL: https://apidocs.chartmetric.com/reference/tag/artist/get/api/artist/id/where-people-listen (consultada 2026-12-21). Preus i ToS: vegeu `fonts.md` §1. L'article d'ajuda https://help.chartmetric.com/en/articles/8212946-where-people-listen-cities no té text [ACCÉS PROVAT, contingut buit].
- Endpoint: `GET /api/artist/{id}/where-people-listen` [DOC]. Requereix JWT (`/api/token`).
- Camps [DOC]: `cities` i `countries` (mapes nom → llista de snapshots) amb `timestp`, `listeners`, `prev_listeners`, `max_listeners`, `artist_city_rank`, `city_affinity`, `is_estimate`, `city_id`, `code2`, `lat`, `lng`, `population`, `market_max_artist_name`.
- Paràmetres [DOC]: `since`/`until` (per defecte 180 dies), `limit` 0–50 («applied to cities and countries independently. Defaults to 10, max 50»), `offset`, `latest`, `date`, `includeEstimates` (per defecte true).
- **Com es calcula** [DOC, cita literal]: «Spotify data for top 50 cities is real prior to Aug 12, 2024.» Després d'aquesta data «the platform only provides estimates and missing days are filled by the Chartmetric model» (`is_estimate: true`). Per tant: tot el que és posterior a 2024-08-12 és estimació, i `includeEstimates=false` en retorna només les dades confirmades (probablement buides per al període recent) [valoració].
- Cobertura geogràfica: només el **top 50 de ciutats** per artista (cap per a ciutats fora del top 50). Que hi surtin Girona o Sabadell és [NO VERIFICAT]: depèn de si són top 50 de l'artista; per a artistes amb públic repartit per Espanya/Llatinoamèrica és poc probable que hi surtin; Barcelona sí és probable [valoració, no provada]. Una ciutat absent és **desconeguda, no zero**.
- Llindar per aparèixer: no documentat [NO VERIFICAT]. Artistes petits: [NO VERIFICAT] (cal prova de mostra).
- Historial: segons `since`; profunditat màxima no indicada [NO VERIFICAT]; abans de 2024-08-12 real, després estimat.
- Cost, quotes, automatització, conservació, derivades, ús comercial: vegeu `fonts.md` §1 (1 crèdit = 0,01 USD per petició, 25 req/s; ToS Sec. 13 «Copy, store, redistribute, or resell any part of the Services;»). Contracte d'API: [NO VERIFICAT].
- Dubte pràctic: **panell i API tenen condicions diferents** i el contracte d'API no s'ha pogut llegir.

### 1b. Soundcharts
- URL: https://developers.soundcharts.com/api/reference/artist/get-local-streaming-audience i https://developers.soundcharts.com/api/reference/artist/get-audience (2026-12-21).
- Cita [DOC]: «Once a week, the endpoint also returns Spotify's "Where people listen" stats, showing the top 50 cities» per a oients mensuals. Sèrie diària d'oients mensuals (28 dies mòbils). Cita: «The API response may not return a value for all dates, as we may miss a day or two.» i «we are interpolating the missing data between two points.» => hi ha interpolació.
- Paràmetres: `startDate`/`endDate` (per defecte 30 dies abans), `limit` màx. 100. Profunditat històrica: [NO VERIFICAT] (no indicada).
- Ciutats: top 50 per artista; llista de `cityKey` en endpoints de «Referential» no llegits [NO VERIFICAT]. Girona/Sabadell: [NO VERIFICAT]. Artistes petits: [NO VERIFICAT]. No hi ha mètode d'estimació documentat més enllà de la interpolació.
- Preus i ToS: `fonts.md` §2 (Starter 50 USD/mes sense premium; premium des de Startup 500 USD/mes; prova de 1.000 crides). Si el local-streaming és premium: [NO VERIFICAT] (la pàgina no ho marca; pot respondre 403).
- Drets: `fonts.md` §2 (§5.3 «caching, or reuse of data obtained from third-party platforms is subject to» els termes de la plataforma).

### Comparació [valoració]
Tots dos arriben a la mateixa dada d'origen (Spotify «Where people listen», top 50 ciutats), amb filtratge a top 50 i estimació/interpolació. Chartmetric: ciutat amb `city_id`, `is_estimate` explícit i `city_affinity`; més transparent sobre l'estimació. Soundcharts: freqüència setmanal. Cap de les dues garanteix Girona/Sabadell.

### 1c. Esborrany de petició de mostra (NO enviat)

> **Assumpte**: Sample request: Spotify city-level monthly listeners for 10 emerging Spanish/Catalan artists (personal, non-commercial research)
>
> Hello,
> I run a personal, non-commercial research project on whether local demand (live shows) can be anticipated from streaming trends for emerging urban and electronic artists in Catalonia. Before subscribing I would like a small sample, or confirmation that the following is available in [your plan / API] and under which terms (storage, derived metrics, non-commercial use).
>
> **Artists (10)**: Saiko, Lildami, Figa Flawas, Judeline, Beny Jr, Ptazeta, La Zowi, 3robi, Mau P, Indira Paganotto.
> **Cities**: Barcelona, Girona, Sabadell, and Madrid as control.
> **Fields per artist and city**: Spotify monthly listeners; date of each value (timestamp); daily or weekly series for the last 24 months; flag showing whether each value is real or estimated/interpolated, and the estimation method; the rank of the city within the artist's top list.
> **Coverage questions**: (1) minimum audience/threshold for a city to be returned; (2) whether Girona and Sabadell exist as cities in your city list (ids/keys); (3) for the 10 artists, in which cities and on which dates there is no value (we treat a missing city as unknown, not zero); (4) maximum history available.
> **Terms questions**: may we keep the sample series locally and compute derived indicators for personal, non-commercial use?
> Thank you.

(La mateixa petició serveix per als dos proveïdors; adaptar «plan/API».)

---

## 2. Agendes de sales (proves HTTP, 2026-12-21)

Mètode: descàrrega d'una pàgina amb `curl` (UA indicat) i recerca de `application/ld+json`/`Event`/`.ics`/RSS i `robots.txt`. No he trobat les condicions d'ús a cap sala (no buscades a fons) [NO VERIFICAT].

| Sala | URL provada | Resultat | JSON-LD `Event` | Altres feeds | robots.txt | Data de publicació de l'anunci |
|---|---|---|---|---|---|---|
| **Sala Apolo** (BCN) https://www.sala-apolo.com/es/agenda | 200 | **Sí, a la pàgina de cada concert** (`/es/evento/...`), no a l'agenda | [DADA OBTINGUDA] camps: `name`, `startDate` («2027-01-21 CET 19:30»), `location` (sala, adreça, sub-sala «La Cinc»), `image`, `url`, `description`. **Sense** `performer`, `offers` ni `datePublished`. El `name` conté l'artista i la data | Cap RSS/iCal | `Disallow: /admin/ /newsletter/ /events-tickets/ /search-result /load-calendar /load-events` (les pàgines d'esdeveniment no hi són) | No |
| **Moog** (BCN) https://moogbarcelona.com/ | 200 | **Sí: 31 `Event` JSON-LD a la pàgina d'inici** [DADA OBTINGUDA] | Camps: `name`, `startDate`, `endDate`, `url`, `image`, `location`, `organizer`, `performer`, `eventStatus`, `eventAttendanceMode`, `offers[]` (preu, `availability`, `validFrom`, `validThrough`) | Hi ha referències a `.ics` (no obert) [NO VERIFICAT] | `Disallow: /wp-admin/ /wp-includes/ /?s= /search` | **No directa.** `offers.validFrom` és l'inici de venda; en els exemples és ~35 dies abans de l'actuació (p. ex. 17/11→21/12), possible regla automàtica: **no usar-ho com a data d'anunci** sense comprovar-ho [valoració] |
| **Razzmatazz** (BCN) https://www.salarazzmatazz.com/ | 200 (www.razzmatazz.com/es/agenda dóna 404; razzmatazz.com 403) | No a la pàgina d'inici | — | — | `Disallow: /agenda/range/ /ca/agenda/range/ /en/agenda/range/` (Nuxt) | No. Agenda amb JS [NO VERIFICAT] |
| **Sidecar** (BCN) https://sidecar.es/ | 200 | No | — | — | `Disallow: /wp-admin/` | Agenda: URL no trobada (/agenda, /events 404) |
| **Laut** (BCN) https://laut.es/ | 200 (8 KB) | No | — | — | `Allow: /` | Agenda no trobada (/agenda 404) |
| **Input** (BCN) https://input.cat/ | 200 | No (només Yoast WebPage) | RSS `/feed/` (entrades de blog) | WP REST `/wp-json/` | `Disallow:` buit | No |
| **Sala Upload** (BCN) | 403 «Access to this page is forbidden» | — | — | — | 403 | No accedir (no he intentat evitar-ho) |
| **La Mirona** (Salt/Girona) https://lamirona.cat/concerts/ | 200 | **No `Event`**: cada concert és un post WordPress amb `NewsArticle` | RSS `/feed/`; WP REST públic `https://lamirona.cat/wp-json/wp/v2/posts` | — | `Disallow:` buit | **No.** El `date`/`datePublished` del post és la data de l'actuació (p. ex. `/2027/01/30/el-chojin/`: `datePublished 2027-01-30T20:00`; API `date` coincideix amb la data a l'URL). Per tant no serveix per saber l'anunci |
| **Black Music Festival** (Girona) https://blackmusicfestival.com/ | 200 | No (Yoast) | **The Events Calendar**: REST `https://blackmusicfestival.com/wp-json/tribe/events/v1/events` [ACCÉS PROVAT; 61 esdeveniments] i iCal `https://blackmusicfestival.com/events/?ical=1` [ACCÉS PROVAT] | iCal `X-Robots-Tag: noindex` | `User-agent: * Disallow:` | **Sí, parcialment**: camp `date` = creació del post (p. ex. «Cimafunk, La Mirona, 2026-10-10» creat 2026-06-16). Però hi ha ediments en bloc (diversos events del 2025 amb `date` 2026-01-14), així que és ruidós |
| **Sabadell: sabadell.cat** | `/ca/agenda` redirigeix a `/agenda` (404) | JSON-LD sense `Event` a la home | — | — | Joomla estàndard (`Disallow: /administrator/ /cache/ ...`) | No |
| Sala Faktoria, Sala Lluna, Sunset Jazz Club, Sala Moog (domini www.salamoog.com), Strenes, La Marfà | URLs provades sense connexió (HTTP 000, domini no resol o falla) | — | — | — | — | Domini correcte [NO VERIFICAT]; cal cercar-lo |

### Dades concretes obtingudes
- Black Music Festival (Tribe REST, `per_page=50`): 61 esdeveniments des de 2024. **Urbans/electrònics a Girona** [DADA OBTINGUDA]: «Hip Hop al Parc» (L'Estació Espai Jove, Parc Central, Girona) el 2024-03-23, 2025-03-15 i 2026-03-14, amb cartell 2026: Babaflow, Vinnie Kairos & Brietwies, Flavia Beaky (anunci `date` 2026-01-15). La resta és blues/jazz/funk (La Mirona, Auditori de Girona…). Camps de l'API: `title`, `start_date`, `end_date`, `venue` (nom, ciutat), `cost`, `categories`, `date`, `modified`, `url`. El títol és el nom de l'acte, no sempre l'artista.
- La Mirona (pàgina `/concerts/` + posts) [DADA OBTINGUDA]: cartell fins a juny 2027, amb noms com El Chojin (2027-01-30), Radikal Fest (2027-01-29), Louis Cato (2027-02-13), Muchachito Bombo Infierno (2027-05); sessions de DJ («El Vespreig de la Mirona DJ Tarada, DJ Enka» 2027-01-23). El rol (teloner/cap de cartell) no surt estructurat.
- Apolo: l'agenda llista subcicles «Afers» (Olivias & Rakel 2027-01-21; loveang3l & Sfistikated 2027-02-18) i clubs (Bresh, Nitsa, Diablada…); rol no estructurat.
- Cap sala ha donat el **rol** (cap de cartell/teloner) estructurat, ni la data d'anunci fiable.

### Drets (només robots; termes no llegits)
Cap de les robots proves impedeix les pàgines d'esdeveniment provades; els robots són recomanacions tècniques, no una autorització d'ús [valoració, per a l'orquestrador]. Termes d'ús de totes les sales: [NO VERIFICAT]. Conservació/derivades/comercial: sense text a citar.

---

## 3. APIs d'esdeveniments

### Ticketmaster Discovery API
- URL: https://developer.ticketmaster.com/products-and-docs/apis/getting-started/ ; https://developer.ticketmaster.com/products-and-docs/apis/discovery-api/v2/ ; termes https://developer.ticketmaster.com/support/terms-of-use/ (2026-12-21).
- Clau: s'obté registrant-se; preu no indicat a la pàgina [DOC: no s'hi diu]. Quota [DOC]: «All API keys are issued with a default quota of 5000 API calls per day and rate limitation of 5 requests per second.»
- Cobertura: «Event coverage is global.» No confirma Espanya, ni Girona/Sabadell/Barcelona [NO VERIFICAT]. La llista de «Supported Country Codes» no s'ha pogut llegir.
- Camps [DOC]: `dates.start`, `_embedded.venues`, attractions, `priceRanges`, `sales.public.startDateTime` (inici de venda pública: indici d'anunci), `classificationName`.
- Historial: només esdeveniments vigents/futurs [NO VERIFICAT: no s'indica].
- Termes [DOC]: «You shall not … Cache or store any Event Content other than for reasonable periods in order to provide the service you are providing.»; «derive revenues from the use or provision of the Ticketmaster API, whether for direct commercial or monetary gain.»; Ticketmaster pot «rate limit or block applications that make a large number of calls to the API that are not primarily in response to direct user actions.» No esmenta IA.
- Provable sense clau: res. Amb clau gratuïta: cercar `countryCode=ES`, ciutat, `classificationName=music`.

### setlist.fm
- URL: https://api.setlist.fm/docs/1.0/index.html ; termes https://www.setlist.fm/help/terms (2026-12-21).
- Clau gratuïta: https://www.setlist.fm/settings/api (cal compte), capçalera `x-api-key`. Endpoints [DOC]: `GET /1.0/search/setlists`, `/artist/{mbid}/setlists`, `/venue/{venueId}/setlists` (concerts **passats**, amb venue i ciutat; per MBID). Els paràmetres de cerca per ciutat/data no s'han pogut llegir [NO VERIFICAT]. Quota: no indicada.
- Termes [DOC]: «You are permitted to use the API solely for non-commercial purposes»; «We reserve the right to implement a fee…»; cal atribució; **«Retain any copies of the Setlist.fm data, except for the purposes of retaining cached information for short periods.»** (prohibit); «You must make direct server calls to the API»; «You may not store any Setlist.fm user data in any data repository which enables any third party access». Aquesta clàusula xoca amb la idea de guardar un històric de concerts [valoració].
- Cobertura a Girona/Sabadell: [NO VERIFICAT].

### Bandsintown
- URL: https://help.artists.bandsintown.com/en/articles/9186477-api-documentation (2026-12-21). `app_id` com a paràmetre; la pàgina **no explica com obtenir-lo**. Endpoints: informació d'artista (nom, id, Facebook) i esdeveniments d'artista (per nom): `upcoming|past|all` i rang de dates; **no cerca per ciutat** [DOC]. Cita: «after the event date, changes made to the event are not sent to the API». Termes d'ús/quotes/ús comercial: no a la pàgina [NO VERIFICAT]. Robots (de `fonts.md`): `ai-train=no`.

### Songkick
- URL: https://www.songkick.com/developer. Cita [DOC]: «We are currently not approving API requests for student projects, educational purposes or hobbyist purposes.» i partnership agreement amb «standard license fee» (import no indicat). **No accessible** per a un projecte personal.

### Resident Advisor
- URL: https://ra.co/terms. Sense API oficial documentada a la política (no s'esmenta cap API) [DOC]; cerca web: només scrapers de tercers [NO VERIFICAT oficialment]. Cites (UK Terms): 4.4(a) «any automated system or software to extract content or data from our Website for commercial purposes» (excepte acord escrit); 4.4(f) «you must not access our Website via a means we have not authorised in writing in advance»; 7.2 «for your own personal, non-commercial use». Robots (`fonts.md`): `Disallow: /api/`. **No usar.**

### Dice
- API oficial: GraphQL «Ticket Holders API» (partners-endpoint.dice.fm/graphql, token via la seva eina de partners) [DOC via cerca; enllaç https://partners-endpoint.dice.fm/graphql/docs/index.html]. Només per a partners (promotors) i dades de venda pròpies; no hi ha programa públic per a tercers [NO VERIFICAT oficialment].

### Fourvenues
Només nota: accés futur autoritzat (vendes agregades). Cap API, quota ni condicions pressuposades. [NO VERIFICAT]

---

## 4. MusicBrainz events

- Consulta: `https://musicbrainz.org/ws/2/event?query=area:{Ciutat}&fmt=json&limit=100` amb ≥2–3 s entre peticions.
- Resultats [ACCÉS PROVAT parcial]:
  - `area:Sabadell` → HTTP 200, **0 esdeveniments** [DADA OBTINGUDA].
  - `area:Girona` → 503 «The MusicBrainz web server is currently busy» (1 prova en dues formes) i `area:Barcelona` → 503; `area:Girona AND type:Concert`, `area:Sabadell AND type:Concert` → 503. Segon intent després de ~15 s: 503 en les tres. **Registrat com a saturació**; no tinc recompte per a Girona ni Barcelona. Total aprox. 12 peticions, cap amb 429.
- Camps previstos [NO VERIFICAT avui]: nom, `life-span.begin`, relacions amb `place` (sala) i artistes. Si són esdeveniments urbans/electrònics: no filtrable per gènere. Llicència/límits: `fonts.md` §3 (CC0 nucli; 1 req/s). La cobertura de festes locals a MusicBrainz és, a priori, escassa (Sabadell = 0) [valoració].

## 5. ListenBrainz

- Docs: https://listenbrainz.readthedocs.io/en/latest/users/api/statistics.html ; https://listenbrainz.readthedocs.io/en/latest/general/data-update-intervals.html (2026-12-21).
- Endpoint `GET /1/stats/artist/{mbid}/listeners?range=` [DOC]: rangs `this_week, this_month, this_year, week, month, quarter, year, half_yearly, all_time`; resposta: `artist_mbid`, `artist_name`, `from_ts`, `to_ts`, `last_updated`, `range`, `total_listen_count`, `listeners[]` amb `listen_count` i **`user_name`**. 204 = estadístiques no calculades; 404 = no existeix. Cita: «includes the total listen count for the entity and top N listeners».
- Actualització [DOC]: estadístiques d'artista «Daily»; nous listens «Daily»; històrics/importacions «1st and 15th of each month».
- Prova [ACCÉS PROVAT / DADA OBTINGUDA] amb Radiohead (`a74b1b7f-...`), `range=month`: HTTP 200; capçaleres `X-RateLimit-Limit: 30`, `X-RateLimit-Remaining: 29`, `X-RateLimit-Reset-In: 2`. Resposta: `total_user_count` 11.380, `total_listen_count` 164.100, `listeners` retorna **8 usuaris amb `user_name`** (dada personal: s'han de descartar, no guardar; només `total_user_count` i `total_listen_count` són agregats).
- No hi ha dimensió geogràfica [valoració, no hi ha cap camp de lloc]. Biaix/mida de la base d'usuaris: no documentat; el valor de Radiohead (11.380 oients/mes) indica una base petita comparada amb Spotify, i per a artistes emergents catalans serà sovint 0/204 [valoració].
- Llicència de dades: la pàgina `general/data-licenses.html` dóna 404 [ACCÉS PROVAT]; llicència exacta [NO VERIFICAT]. Límits de ritme: capçalera 30 per finestra de 2 s observada; no documentat en text.
- Històric: només rangs (setmana/mes/…); sèrie diària: cal snapshots propis.

## 6. Festivals i ràdios

- Cruïlla (https://cruillabarcelona.com/): 200; 1 JSON-LD sense `Event`; robots `User-agent: *` sense bloqueig global [ACCÉS PROVAT]. Primavera Sound: 200, sense JSON-LD. Sónar (https://festivalsonar.com/): 200, sense JSON-LD. Cartells amb data d'anunci: no estructurats [NO VERIFICAT].
- Girona: Black Music Festival (vegeu §2) és l'únic amb feed estructurat. Strenes i La Marfà: dominis provats no responen [NO VERIFICAT].
- Sabadell, Festa Major: no s'ha localitzat cap font estructurada.
- Flaix FM (https://www.flaixfm.cat/): 403 a la pàgina d'inici; llistes reutilitzables: [NO VERIFICAT]. Los40, Flaixbac, iCat, Cadena SER Girona: no provats avui (vegeu `fonts.md` §9c per Los40, anti-bot).

## 7. Shazam i Google Trends

- Shazam: sense canvis respecte a `fonts.md` (robots `Disallow: /shazam/v1/`, `/v3/`, `*/events/*`). Via autoritzada nova: Chartmetric exposa «Shazam Track Charts» amb filtre de ciutat (https://apidocs.chartmetric.com/reference/tag/charts/get/api/charts/shazam) [DOC via cerca; no llegit]; cobertura de Barcelona: [NO VERIFICAT]. Només charts (cançons), no per artista.
- Google Trends API (alpha): sense canvis respecte a `fonts.md` §9e; no sol·licitada.

## 8. Plataformes bloquejades
Spotify, YouTube, TikTok, Instagram, Last.fm, Deezer: sense canvis respecte a `fonts.md`. (L'únic canvi és que Chartmetric/Soundcharts reexposen la dada de ciutat de Spotify en pagament; vegeu §1 i les condicions de tercers de Soundcharts §5.3.)

---

## Taula resum per evidència i ciutat

Llegenda: **0 €** = sense cost; **clau** = clau gratuïta; **€** = de pagament; **cap** = cap font viable avui.

| Evidència | Barcelona | Girona | Sabadell |
|---|---|---|---|
| (1) Sèrie d'escoltes amb dates (artista) | 0 €: Wikimedia pageviews (proxy d'interès, ja a `fonts.md`); ListenBrainz (agregat de total d'oients, base petita). € Chartmetric/Soundcharts (oients mensuals Spotify, diaris) | igual | igual |
| (2) Audiència per ciutat | € Chartmetric/Soundcharts (top 50 ciutats; estimat després de 2024-08-12) | € només si Girona és top 50 de l'artista [NO VERIFICAT]; si no, desconegut | € només si Sabadell és top 50 [NO VERIFICAT]; més improbable |
| (3) Actuacions anunciades (sala, data, rol) | 0 €: JSON-LD a Sala Apolo (pàgina de concert) i Moog (home, amb `performer`); clau: Ticketmaster (si cobreix ES); rol: no | 0 €: Black Music Festival (Tribe REST/iCal) i La Mirona (posts WP, sense JSON-LD); sense rol | cap trobada (MusicBrainz 0; dominis de sales no accessibles) |
| (4) Vendes d'entrades | Cap pública. Només indicis: `offers.availability` a Moog (`InStock`); Ticketmaster `sales.public.startDateTime` (inici de venda, no vendes). Vendes reals: només amb accés autoritzat (Fourvenues/Dice via promotor) | cap | cap |

## Les 3 vies que més poden canviar la decisió

1. **Mostra de 10 artistes a Chartmetric o Soundcharts** (§1c). Decideix si Girona/Sabadell existeixen en les dades d'audiència. Cost: un mes de panell (Chartmetric des de 40 USD/mes) o 5 USD de crèdit d'API (≈500 peticions) per provar `where-people-listen`; incertesa alta: la dada és top 50 i estimada després d'agost 2024, i els termes d'emmagatzematge de l'API no estan llegits. Si Girona/Sabadell no hi surten, l'evidència (2) per a elles és impossible per aquesta via.
2. **Agendes estructurades de les sales (Apolo, Moog, Black Music Festival, La Mirona)**. Cost 0 €, ~1 petició per sala i dia. Dona sala/data/artista per a Barcelona i Girona, **però no el rol ni l'anunci fiable**; per saber què es coneixia abans caldria guardar instantànies pròpies (data de primera observació), cosa que falta definir amb drets. Incertesa mitjana: cobertura urbana/electrònica baixa a Girona i sense Sabadell.
3. **Ticketmaster Discovery (clau gratuïta) + setlist.fm (clau gratuïta)**. Cost 0 €, però **incertesa jurídica alta**: Ticketmaster només permet emmagatzemar «reasonable periods»; setlist.fm prohibeix retenir còpies (només cau curt). Útil per validar cobertura d'Espanya i concerts passats; no per a un històric acumulat.

Via 4 (menys decisiva): mostrar si ListenBrainz té oients per als 10 noms (probablement 204/0).

## Dubtes de drets per a l'orquestrador (cites literals)

1. **Ticketmaster** (https://developer.ticketmaster.com/support/terms-of-use/): «Cache or store any Event Content other than for reasonable periods in order to provide the service you are providing.» i «derive revenues from the use or provision of the Ticketmaster API, whether for direct commercial or monetary gain.»
2. **setlist.fm** (https://www.setlist.fm/help/terms): «You are permitted to use the API solely for non-commercial purposes»; «Retain any copies of the Setlist.fm data, except for the purposes of retaining cached information for short periods.»; «you must display attribution».
3. **Songkick** (https://www.songkick.com/developer): «We are currently not approving API requests for student projects, educational purposes or hobbyist purposes.»
4. **Resident Advisor** (https://ra.co/terms): «you must not access our Website via a means we have not authorised in writing in advance»; «for your own personal, non-commercial use»; robots `Disallow: /api/` (de `fonts.md`).
5. **Chartmetric** (https://apidocs.chartmetric.com/...where-people-listen): «Spotify data for top 50 cities is real prior to Aug 12, 2024.» (després, estimació del proveïdor; calen dues etiquetes: real/estimat). ToS: «Copy, store, redistribute, or resell any part of the Services;» (`fonts.md`); el contracte d'API no llegit.
6. **Soundcharts**: «we are interpolating the missing data between two points.» (§get-local-streaming-audience) i ToS §5.3: «Any export, sharing, redistribution, caching, or reuse of data obtained from third-party platforms is subject to» els termes de la plataforma tercera.
7. **ListenBrainz**: les respostes inclouen `user_name` (dada personal d'usuaris de tercers) que s'ha de descartar abans de guardar res; llicència de dades no localitzada (pàgina 404).
8. **Agendes de sales** (Apolo, Moog, La Mirona, Black Music Festival, Razzmatazz): no he llegit cap terme d'ús. Robots: Apolo `Disallow: /load-calendar /load-events /events-tickets/`; Razzmatazz `Disallow: /agenda/range/`; Moog `Disallow: /?s= /search`; La Mirona i BMF `Disallow:` buit. L'iCal de BMF porta `X-Robots-Tag: noindex`. Decidir si es pot llegir una vegada per sala i guardar-ne els camps públics i factuals (sala, data, artista).
9. **Wikimedia i MusicBrainz**: sense canvis (`fonts.md`); recordatori que el UA de proves no porta contacte i MusicBrainz el demana.
