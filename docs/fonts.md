# CrowdMatch Radar: fitxes de fonts

Data de verificació: 2026-12-21. Autor: agent de fonts. Aquest document **extreu documentació i registra proves d'accés**; no és assessorament jurídic. La interpretació final de drets correspon a l'orquestrador.

Etiquetes: **[DOC]** llegit a la documentació vigent (amb URL); **[MESURAT]** he fet la petició avui; **[NO VERIFICAT]** no he pogut confirmar-ho (pàgina inaccessible, JS, o no cercat).
Les cites són textuals i curtes. Usos: consulta manual / automatització-API / emmagatzematge històric / mètriques derivades / IA-LLM.

Nota sobre les proves: User-Agent usat `crowdmatch-radar/0.1 (personal, non-commercial research)`. **No inclou contacte** i Wikimedia diu que cal (vegeu fitxa 4): en proves ràpides vaig rebre 429. A producció cal un UA amb URL/correu de contacte.

---

## 1. Chartmetric

- Docs: https://chartmetric.com/data , https://chartmetric.com/use-cases/live-events-venues , https://chartmetric.com/pricing , https://chartmetric.com/terms-of-service , https://help.chartmetric.com/en/articles/265 (la pàgina només mostra el títol «Chartmetric Help Articles»; sense contingut sobre drets d'API) [MESURAT: HTTP 200, contingut buit]. Docs tècniques: api.chartmetric.com/apidoc [NO VERIFICAT, no llegida].
- Camps útils: [DOC] per a Spotify, «Top listening cities and countries»; per a YouTube, geografia i demografia d'audiència; seguiment de playlists, xarxes, charts, ràdio («Coverage and refresh cadence vary by source and metric»). Sales: pàgines de venue amb capacitat, adreça, últim concert, artista principal; filtre de venues per ciutat/país/capacitat; «Top Cities» per oients mensuals; «Venue Journey» (on van tocar abans/després) [DOC live-events-venues]. La pàgina **no afirma** servir específicament per descobrir emergents per ciutat.
- Primer/últim dia i profunditat històrica: [NO VERIFICAT] (la pàgina /data diu que no la indica).
- Geografia: ciutat i país (Spotify, YouTube) [DOC]. Cobertura concreta de Barcelona/Girona/Sabadell: [NO VERIFICAT].
- Cost [DOC pricing]: API pay-as-you-go, «1 credit ($0.01) per request, 2 for Premium endpoints; 25 requests/sec limit»; API Fixed Rate 350–6.500 USD/mes; panell Manager 40 USD/mes (premium data per a 10 artistes), Premium 117 USD/mes, Ultra 150 USD/mes (anual); Day Pass 30 USD; Research Pass 70 USD (72 h). Nous comptes API: 5 USD de crèdit (500 peticions) sense targeta. «API access is sold separately» del panell.
- Drets, panell vs API [DOC ToS]:
  - Secció 12: «Use bots or automated tools to extract data without authorization;» i «Circumvent access limits or licensing constraints;».
  - Secció 13: «Copy, store, redistribute, or resell any part of the Services;» i «Claim ownership of any derived content from the Services.»
  - Sec. 6.1: subscripcions donen «time-limited, revocable, non-transferable access».
  - No hi ha clàusula explícita sobre IA/ML ni ús comercial; sí «develop a competing product».
  - L'API és el canal autoritzat per a l'accés programàtic (Sec. 11, «Programmatic access to core data endpoints»); si el seu contracte d'API permet emmagatzemar no ho he pogut llegir [NO VERIFICAT]. El panell es consulta manualment; el text de la ToS no permet guardar-ne còpies.
- Usos permesos: consulta manual panell: sí (amb subscripció). Automatització/API: sí amb pla d'API. Emmagatzematge històric: **dubtós** (Sec. 13 «store»; contracte API no llegit). Mètriques derivades: dubtós («derived content» no es pot reclamar com a propi). IA/LLM: no esmentat.
- Quan seria més pràctic usar-lo que el radar propi: [valoració, no jurídica] si es vol ciutats de Spotify/YouTube per a molts artistes, histories llargues i sales/línies de cartell sense muntar-ho, a canvi de 40–150 USD/mes (panell) o ~0,01 USD per petició (API). Resol ja: descobriment per ciutat, dades de venues, playlists. Per a ~100 artistes amb 1 consulta/dia, l'API PAYG costaria ~30 USD/mes per endpoint, de l'ordre d'una subscripció Premium; el panell és més barat si només es consulta manualment.

## 2. Soundcharts

- Docs: https://developers.soundcharts.com/api/reference/artist/get-artists , https://developers.soundcharts.com/api/reference/artist/get-local-streaming-audience , https://developers.soundcharts.com/pricing , ToS https://soundcharts.com/en/terms .
- `POST /api/v2/top/artists` [DOC]: «This premium endpoint ranks artists by global, country, or city stats… designed for A&R discovery and research within our database.» Filtres: `countryCode` (ISO), `cityKey`, període (`month`/`quarter` a país/ciutat), `careerStage` (superstar…long_tail), `growthLevel` (explosive_growth…decline), `artistGenres`, `firstReleaseDate`, etc. «This endpoint is restricted to specific plans» (403 si no). Mètriques per ciutat: seguidors Instagram, oients mensuals Spotify, vistes YouTube, plays de ràdio. Aclariment: «country and city data for some platforms covers only each artist's top markets, so artists appear in a ranking only if that market is a key one for them.» => **absència a una ciutat = desconegut, no zero**.
- `GET /api/v2/artist/{uuid}/streaming/{platform}` [DOC]: valors diaris d'oients mensuals de Spotify (28 dies mòbils) i vistes YouTube; setmanalment inclou «Where people listen… the top 50 cities for monthly listeners». «The API response may not return a value for all dates». `limit` màx. 100. La pàgina no marca l'endpoint com a premium però pot retornar 403 per pla. Profunditat històrica i cobertura de ciutats més enllà del top 50: [NO VERIFICAT].
- Preu [DOC pricing]: Starter 50 USD/mes (10.000 peticions; **sense** endpoints premium), Developer 250 USD (500.000), Startup 500 USD (4 M; **premium: sí**), Business 900, Scale 1.700, Enterprise 4.500. Límit: 5.000 RPM. No hi ha pla gratuït; «Free trial (limited to 1,000 total calls)» a la guia d'inici (developers.soundcharts.com/api/terms-of-service).
- Drets [DOC ToS]: §5.1 prohibeix usar el servei «in a commercial form without the prior written authorization»; §5.3: «Any export, sharing, redistribution, caching, or reuse of data obtained from third-party platforms is subject to» els termes de la plataforma tercera; el servei és «reserved to an individual use by the User within the framework of his/her professional activities»; §5.3 prohibeix «Any public exploitation of the Service and data collected and aggregated». No esmenta IA/LLM. §4.5: en tancar el compte es suprimeixen les dades.
- Usos: consulta manual: sí (pla de pagament). API: sí. Històric: incert (§5.3 caching condicionat a termes de tercers). Derivades: incert. IA: no esmentat. Cost mínim per al nostre cas: Starter 50 USD/mes només si no necessita premium; el descobriment (`top/artists`) exigeix Startup 500 USD/mes.

## 3. MusicBrainz i Wikidata

- Límit de ritme [DOC] https://musicbrainz.org/doc/MusicBrainz_API/Rate_Limiting : «Currently that rate is (on average) 1 request per second» per IP; cal UA amb contacte («enough information in the User-Agent string for us to contact the maintainers»); excés: 503. Global: 300 req/s.
- Llicència [DOC] https://musicbrainz.org/doc/About/Data_License : dades bàsiques «licensed under the CC0, which is effectively placing the data into the Public Domain»; la resta, «Creative Commons Attribution-NonCommercial-ShareAlike 3.0». IA/emmagatzematge: no esmentats.
- [MESURAT] una cerca avui va retornar HTTP 503 «web server is currently busy» (no concloent; possiblement saturació global).
- Camps útils: MBID, noms, país/àrea, data d'inici, ISRC/enllaços externs (identificadors cap a Wikidata/Deezer/Spotify). Sense mètriques d'audiència.
- Wikidata: CC0 [NO VERIFICAT a la pàgina oficial; és el que es coneix], sota la política de rate limits de Wikimedia (vegeu fitxa 4). [MESURAT] `wbsearchentities` va donar 429 amb el meu UA sense contacte.
- Usos: tots sí per a dades CC0 (còpia local inclosa) [DOC]; per a la part CC BY-NC-SA: ús no comercial amb atribució i compartir igual (el projecte és personal/no comercial). Cost 0 €.

## 4. Wikimedia Analytics Pageviews (clau per passar de llengua a país)

- Docs: https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/reference/page-views.html ; política https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/access-policy.html ; límits https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits .
- Camps: per article i projecte (`es.wikipedia`, `ca.wikipedia`, `nl.wikipedia`, `en.wikipedia`), diari/mensual, agent (user/spider), access.
- Primer dia: [DOC] «These endpoints serve data starting on July 1, 2015.» Últim dia: [MESURAT] `per-article` de 2026-12-15..17 va respondre (valors 879/dia per `Rosalía_(cantante)` a es.wikipedia); `top-per-country` de 2026-12-19 i 12-20 OK, **2026-12-21 → 404** («we either do not have data for those date(s)») => latència d'1–2 dies.
- Geografia de `per-article`: només llengua/projecte [DOC]. **Dades per país: sí existeixen però només per als articles més vistos**:
  - [MESURAT] `GET https://wikimedia.org/api/rest_v1/metrics/pageviews/top-per-country/ES/all-access/2025/11/01` funciona i retorna `articles[]` amb `article`, `project`, `views_ceil` i `rank`. Format correcte: `/top-per-country/{COUNTRY}/{access}/{yyyy}/{mm}/{dd}` (diari; sense dia → 404 «invalid route»; `all-days` → 400).
  - [MESURAT] També `NL`; dates des de 2022/01/01 (provades 2022, 2023, 2024, 2025 i 2026).
  - [MESURAT] Una resposta típica conté 126–213 articles per país i dia (de tots els projectes mesclats). Llindar: l'últim element és de `views_ceil` ≈ 1.100–1.200 (ex. ES 2026-12-19: rang 126 `Pep_Guardiola` 1.200; ES 2025-11-01: rang 213 amb 1.100). Els valors s'arrodoneixen amunt (`views_ceil`) i hi ha un llindar de privadesa.
  - [MESURAT] També `top-by-country/{project}/{access}/{yyyy}/{mm}` (mensual) retorna rang de països per projecte (p. ex. es.wikipedia: ES, MX, AR… amb `views` per intervals i `views_ceil`), útil per saber d'on ve la lectura d'una llengua, no per article.
  - **Implicació [valoració]**: per a un artista emergent (Rosalía té uns 879 vistes/dia totals a es.wikipedia, per sota del llindar de ~1.100 per país) l'article **no apareixerà** al top-per-country. Només hi surten pics grans (notícies, morts, estrenes). Per tant la dada país de Wikipedia és útil com a **alerta de pics** en artistes ja grans, no com a mesura de base per a emergents. Absència = desconegut, no zero. No hi ha dades per ciutat.
- Límits [DOC]: «Unauthenticated bot requests with a compliant User-Agent: 200 req/min»; sense identificació més enllà de la IP: 10 req/min (mediawiki.org Rate limits). [MESURAT] rebo 429 «You are making too many requests» amb el UA genèric sense contacte ràfega d'~8 peticions; cal UA tipus `<client>/<versió> (<contacte>)`. L'access policy diu que sense UA «may be blocked without notice».
- Llicència: «Data provided by the API is available under the CC0 1.0 license» [DOC access policy]; també «Terms of use and privacy policy» de Wikimedia. No esmenta IA.
- Usos: manual sí; API sí; històric sí (CC0); derivades sí; IA/LLM: cap restricció a l'access policy (dades CC0). Cost 0 €. Descàrregues massives a dumps.wikimedia.org [DOC].

## 5. Deezer API

- Docs: https://developers.deezer.com/api ; termes https://developers.deezer.com/termsofuse .
- Camps: `GET api.deezer.com/artist/{id}` amb `nb_fan` i `nb_album` [MESURAT: Rosalía id 554792 → `nb_fan` 1.078.259, `nb_album` 37]; cerca `search/artist`; `chart/0/artists`; `artist/{id}/related` [MESURAT 200]. Sense clau per a dades públiques [MESURAT]. Sense historial: és un valor actual (el radar hauria d'acumular snapshots). Geografia: `chart/{id}` per gènere; país/ciutat: no [NO VERIFICAT].
- Quota: la doc no la mostra (la pàgina només diu «You have to login to accept the terms and conditions of the simple API»); 6 peticions seguides van donar 200 [MESURAT]; els «50 peticions/5 s» són [NO VERIFICAT]. ToS II(d): «subject to any use limitations, quotas, rate limits».
- Drets [DOC ToS]:
  - III(4): «The Developer is not authorised either to make any local copy of any Content available through the Services.» (no es pot extreure contingut per crear una base de dades).
  - III(8): «The Developer is not authorised to use any Content in connection with any artificial intelligence systems.»
  - III(1) ingressos: prohibits sense acord escrit; II(d): ús «exclusive… for non-commercial purposes».
  - III(10): prohibeix «derivative works». IX: cal cessar ús i eliminar contingut si es resol. II(i): Deezer pot suspendre l'accés «at any time, for any reason».
- Usos: consulta manual sí; API automatitzada: sí amb condicions (Deezer té quotes); **emmagatzematge històric: la clàusula III(4) sembla prohibir-lo**; mètriques derivades: incert/probable no (III(10)); IA/LLM: **no** explícit. Cost 0 €.

## 6. Spotify, YouTube, Instagram, TikTok

### 6a. Spotify
- Docs: https://developer.spotify.com/policy [DOC].
- Clàusules: III.14 prohibeix «use the Spotify Platform or any Spotify Content to train a machine learning or AI model»; III.13: «Do not analyze the Spotify Content or the Spotify Service for any purpose» i «creating new or derived listenership metrics, benchmarking, functionality, usage statistics»; III.10 «Spotify is for personal, non-commercial use»; ret. de dades personals «only as long as is necessary».
- Gratuït amb compte de desenvolupador (no creat). Dades per país/ciutat via API oficial: [NO VERIFICAT] (els oients mensuals/ciutats no els ofereix l'API que jo conegui; no he comprovat).
- Usos: manual sí (app); API: només per als casos permesos; **emmagatzematge/derivades/IA: no segons III.13–14**. «Fer estadística en lloc d'entrenar IA no elimina les restriccions» (III.13 cobreix mètriques derivades).

### 6b. YouTube Data API
- Docs: https://developers.google.com/youtube/terms/developer-policies , https://developers.google.com/youtube/v3/determine_quota_cost [DOC].
- Quota: «10,000 units per day combined for all other endpoints»; `channels.list`, `videos.list` 1 unitat; `search.list` té límit propi (100 crides/dia segons la pàgina, la xifra pot haver canviat; [DOC]).
- Emmagatzematge: «must not store statistics retrieved as Non-Authorized Data for more than 30 days» (§III.E.4.b); «for no longer than 30 calendar days» (E.4.c); «must either delete or refresh the stored data» (E.4.d).
- Derivades: «access or use API Data to create new or derived data or metrics» (E.4.h) i «not permitted to use the number of likes… to calculate other metrics»; §III.L només per a «audited developers with analytics use cases». IA/ML: sense clàusula (no trobada) [DOC: absència].
- Geografia: dades de país/ciutat només amb OAuth del propietari del canal (YouTube Analytics API) [NO VERIFICAT]. Històric: no hi ha històric públic de subscriptors; cal snapshots, però la regla de 30 dies impedeix conservar-los.
- Usos: manual sí; API sí; **històric: no més enllà de 30 dies**; derivades: restringides; IA: no esmentat.

### 6c. Instagram Graph API (business discovery)
- Docs: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/business-discovery [DOC].
- Requisits: consulta feta des d'un compte professional propi; l'objectiu ha de ser compte Business o Creator. Retorna `followers_count` i `media_count`. «Data about age-gated Instagram professional accounts will not be returned.» Permisos i revisió d'app: «Refer to the endpoint's reference documentation» [NO VERIFICAT]. Límits de ritme: no a la pàgina [NO VERIFICAT]. Hi ha fils de fòrum (desembre 2026) que informen de `followers_count` buit [NO VERIFICAT, no oficial].
- Geografia: cap. Històric: cap (snapshots propis). Termes de Meta Platform: [NO VERIFICAT].

### 6d. TikTok Research API
- Docs: https://developers.tiktok.com/products/research-api/ [DOC].
- Elegibilitat: «Qualified researchers in the U.S., Europe, Canada, and Brazil»; cal institució acadèmica o «Not-for-profit and/or independent research institution», independència d'interessos comercials, «ethical review», proposta i termes de Research Tools. Resposta en ~4 setmanes.
- Conclusió extreta de la doc: un projecte personal no afiliat probablement **no és elegible** [valoració; decisió per a l'orquestrador]. Dades: perfils i contingut públic.

## 7. Last.fm

- Docs: https://www.last.fm/api ; ToS https://www.last.fm/api/tos [llegides via curl, WebFetch donava 402]. Pàgina del mètode `geo.getTopArtists` no llegida [NO VERIFICAT].
- [MESURAT] `geo.gettopartists&country=spain` sense clau: error 6 «missing a required parameter».
- **Canvi clau [DOC ToS]**: «If you wish to access and use the API and Last.fm Data, other than for scrobbling, then you are required to have an active Pro account.» Pro costa 4,99 EUR/mes [DOC https://www.last.fm/pro]. «Use of the API under these terms is specific to small, non-commercial, personal projects only.» «Commercial / Academic use: … you must contact us and get Last.fm's consent before using the API.»
- Altres clàusules: «Mass harvesting or collection of Last.fm Data is strictly prohibited, including the training of AI.»; llicència «to access, temporarily cache, process and display Last.fm Data solely for non-commercial purposes»; §2.8 prohibeix «bulk-download Last.fm Data, including to build or compile a bulk dataset or archive» i «make excessive or unnecessary API requests»; la llicència exclou imatges i àudio; cal acreditar Last.fm; màxim 3 claus.
- Camps: `geo.getTopArtists` (país), `artist.getInfo` (oients, playcount) [NO VERIFICAT, de coneixement general]. Història: valor actual; per història cal snapshots, però §2.8 i «temporarily cache» ho limiten.
- Usos: manual sí; API amb Pro i ús personal: sí amb condicions; **emmagatzematge històric: no**; derivades: incert; IA: **no** (explícit).

## 8. GDELT DOC 2.0 API

- Docs: https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/ (2017-06-20) [DOC via curl].
- Finestra: [DOC] «the API now searches a rolling window of the last 3 months of coverage» i «searches back to January 1, 2017» (text contradictori: les cerques de rang es limiten a 3 mesos). [MESURAT] una consulta `artlist` amb `startdatetime=20260101…enddatetime=20260110…` i `sourcecountry:spain` va retornar articles de gener 2026 (~11 mesos enrere), cosa que no encaixa amb «3 mesos»; no concloent (la resta de proves van ser 429 o sense resposta).
- Límit: [MESURAT] «Please limit requests to one every 5 seconds or contact kalev.leetaru5@gmail.com for larger queries» (resposta 429 literal; a vegades en tinc amb 6–8 s entre peticions).
- Filtres: `sourcecountry:`, `sourcelang:` [MESURAT: `sourcecountry:spain` acceptat]; 65 llengües traduïdes [DOC]. Modes: `artlist`, `timelinevol`… Granularitat: país de la font i llengua, no ciutat.
- Termes: pàgina «Terms of Use» de https://www.gdeltproject.org/about.html : no he pogut llegir el text (WebFetch bloquejat; l'enllaç existeix) [NO VERIFICAT]. Ús: manual/API sí amb límit; històric/derivades/IA: [NO VERIFICAT]. Cost 0 €.

## 9. Fonts independents

### 9a. RSS de premsa musical (proves HTTP avui)
Responen i són actuals [MESURAT]:

| Feed | URL | Elements | Llengua / cobertura |
|---|---|---|---|
| Mondo Sonoro | https://www.mondosonoro.com/feed/ | 10 | ES, indie/urbana |
| Hipersónica | https://www.hipersonica.com/feed/ | 11 | ES |
| Rap Nacional | https://www.rapnacional.com/feed/ | 10 | ES, rap/urbana |
| Rockdelux | https://www.rockdelux.com/feed | 100 | ES |
| Enderrock | https://www.enderrock.cat/rss | 50 | **CA** |
| 3voor12 (VPRO) | https://3voor12.vpro.nl/rss.xml | 20 | **NL** |
| NPO Radio 3 | https://www.nporadio3.nl/rss | 50 | NL |
| DJ Mag | https://www.djmag.com/rss.xml | 15 | EN, electrònica |
| Mixmag | https://mixmag.net/rss.xml | 80 | EN, electrònica |
| NME | https://www.nme.com/feed | 10 | EN |
| Pitchfork | https://pitchfork.com/feed/feed-news/rss | 1+ | EN |

No responen o ja no existeixen [MESURAT]: residentadvisor/ra.co RSS (404), funx.nl/rss (404), festivalinfo.nl/rss (404), 3voor12.nl/rss (404), mixmag.es (404), thefader.com/rss (404), complex.com/music/rss (404), elperiodico (403), metalinjection (403), dancetour.nl (526), serielizados (és d'altres temes). Fallides de connexió (HTTP 000): fvfn.es, jenesaispop.com, indiespot.net, rapology.com, gonzomusic.nl, hiphopinhetnederlands.nl, poppodium.nl, hhnl.nl, ondafm.cat (pot ser transitori). Termes d'ús de cada diari: [NO VERIFICAT]; un RSS està pensat per a lectura/sindicació de titulars i enllaços, no per republicar el text.

### 9b. Agendes de sales i festivals (només robots.txt [MESURAT])
- Melkweg: `User-agent: * Allow: /`, sitemap públic; pàgina d'agenda 200. No he trobat RSS/iCal/JSON.
- Paradiso: robots amb bloquejos per a bots concrets, `User-agent: *` només declara sitemap; pàgina de programa 200.
- Primavera Sound: `Disallow: /login /wishlist /checkout`; sitemap públic. Cruïlla: `Disallow: /wp-admin/`; sitemap. Dekmantel: `Allow: /`; ADE: `Disallow: /cpresources/ /screen/`.
- Sónar (sonar.es): robots.txt retorna HTML de l'app, no un robots real [NO VERIFICAT]. Razzmatazz: 404 al robots; Sala Apolo: sense connexió; **Sala Upload: 403** (no accedir).
- Termes d'ús / iCal / JSON per sala: [NO VERIFICAT]. Cap he intentat scrapejar.
- Ticketing/agendes: ra.co robots: `Disallow: /api/`, `/widget`, `/pro/`; Songkick: bloqueja molts bots; **Bandsintown: `Content-Signal: search=yes, ai-input=yes, ai-train=no`**; Ticketmaster.es: restriccions múltiples. No s'ha provat cap accés.

### 9c. Ràdios
- Radio 538: robots bloqueja paràmetres de consulta; NPO Radio 2 i FunX: «User-agent: GPTBot Disallow: /», la resta permès; FunX bloqueja Googlebot-image a `/music/artists`; Flaix FM: robots permissiu; Cadena 100: només rutes d'administració/cerca bloquejades; Los40: protecció anti-bot («Please enable JS and disable any ad blocker») [MESURAT]. Si publiquen llistes reutilitzables en format estructurat: [NO VERIFICAT].

### 9d. Shazam
- robots.txt [MESURAT]: `Disallow: /shazam/v1/`, `/shazam/v3/`, `*/events/*`. No hi ha API pública oficial per a charts de ciutat que jo hagi confirmat; accés útil i permès: [NO VERIFICAT]; **no s'ha de scrapejar** les rutes bloquejades.

### 9e. Google Trends
- [DOC via cerca] https://developers.google.com/search/apis/trends i el bloc https://developers.google.com/search/blog/2025/07/trends-api : API en **alpha**, accés per sol·licitud; «rolling window of the last 5 years»; breakdown per regió/subregió ISO 3166-2 (incloria Catalunya, ES-CT, [NO VERIFICAT si està disponible]); valors d'interès relatiu, no volums. No s'ha vist ampliació el 2026 [NO VERIFICAT]. Termes: no llegits. No s'ha sol·licitat accés.

## 10. Fourvenues
Només nota: l'ús futur seria amb vendes agregades i accés autoritzat; no es pressuposa cap API, quota ni condicions. [NO VERIFICAT].

---

## Taula resum

| Font | Accés avui sense cost | Històric | Geografia | Ús permès per al cas (radar personal, no comercial, local) |
|---|---|---|---|---|
| Chartmetric | No (5 USD de crèdit inicial; resta de pagament) | Per verificar | Ciutat/país | Amb condicions: ToS prohibeix «store, redistribute» |
| Soundcharts | No (prova d'1.000 crides; mínim 50 USD/mes) | Per verificar | País; ciutat (top 50 setmanal Spotify, ciutats clau) | Incert: ús professional individual; caching condicionat |
| MusicBrainz | Sí (1 req/s) | Metadades, sense audiència | Àrea/país d'artista | Sí (CC0; part NC-SA amb atribució) |
| Wikidata | Sí | Metadades | — | Sí (CC0) [NO VERIFICAT a la font] |
| Wikimedia pageviews per article | Sí | Des de 2015-07-01 | Llengua/projecte | Sí (CC0) |
| Wikimedia top-per-country | Sí | Des de 2022-01-01 com a mínim [MESURAT] | País, **només articles >~1.100 vistes/dia** | Sí (CC0), però no cobreix emergents |
| Deezer | Sí (sense clau) | No (valor actual) | No | **No/incert**: «not authorised… any local copy»; «artificial intelligence» |
| Spotify | Amb clau gratuïta | No | No confirmat | **No** per derivades/anàlisi/IA |
| YouTube | Amb clau gratuïta (10.000 u/dia) | Màx. 30 dies guardats | País només amb OAuth del propietari [NO VERIFICAT] | Amb condicions; no guardar >30 dies |
| Instagram | Amb app/permisos Meta | No | No | Per verificar; poc pràctic |
| TikTok Research | No elegible probable | — | — | No (només acadèmics/no lucratius afiliats) |
| Last.fm | **No: cal Pro (4,99 EUR/mes)** | No | País | Amb condicions; **prohibeix IA i bulk dataset** |
| GDELT DOC 2.0 | Sí (1 req/5 s) | 3 mesos documentats; un test va arribar a gener 2026 | País de la font, llengua | Termes no llegits; probable sí no comercial [NO VERIFICAT] |
| RSS premsa | Sí | Només últims ítems | Llengua/mitjà | Lectura de titulars: probable sí; termes no llegits |
| Agendes sales/festivals | Pàgines públiques; sense feed trobat | — | Ciutat | Incert (termes no llegits) |
| Shazam | No confirmat | — | — | No scrapejar |
| Google Trends API | Alpha per sol·licitud | 5 anys | Regió ISO 3166-2 | No llegits |

---

## Costos per a 20, 100 i 500 artistes

Hipòtesi: 1 consulta/dia per artista i font, 30 dies. [PROJECCIÓ] llevat de les mesures marcades; els preus són de la taula pública [DOC].

| Font | 20 artistes | 100 | 500 | Cost/mes mínim públic |
|---|---|---|---|---|
| Wikimedia per article (×4 edicions: es, ca, en, nl) [PROJECCIÓ] | 80 req/dia | 400 | 2.000 (≈10 min a 200 req/min) | 0 € |
| Wikimedia top-per-country (ES, NL, ×N dies) [MESURAT funcionalment] | 2 req/dia | 2 | 2 | 0 € |
| MusicBrainz (1 cerca per artista nou, un cop) [PROJECCIÓ] | ~20 un cop | ~100 | ~500 (≈8 min a 1/s) | 0 € |
| GDELT (1 req/artista, 1 cada 5 s) [PROJECCIÓ] | 20 (≈2 min) | 100 (≈8 min) | 500 (≈42 min) | 0 € |
| YouTube Data (`channels.list` 1 u) [PROJECCIÓ] | 20 u/dia | 100 | 500 (límit 10.000) | 0 € |
| Deezer (`artist/{id}`) [PROJECCIÓ; ToS dubtós] | 20 | 100 | 500 | 0 € |
| Last.fm (`artist.getInfo`) [PROJECCIÓ] | 20 | 100 | 500 | **4,99 EUR (Pro)** |
| Soundcharts (1 req/dia/artista) [PROJECCIÓ] | 600/mes → Starter 50 USD | 3.000/mes → Starter 50 USD | 15.000/mes → Developer 250 USD | **50 USD** (sense premium); 500 USD amb premium |
| Chartmetric API PAYG (0,01 USD/req; 2 si premium) [PROJECCIÓ] | 600 req/mes = 6 USD | 30 USD | 150 USD | PAYG; panell des de 40 USD/mes |
| RSS (8–10 feeds, 1 vegada/hora) [PROJECCIÓ] | ~200 req/dia | ~200 | ~200 | 0 € |
| Instagram / TikTok / Spotify | no es projecta: bloqueig de drets o elegibilitat | | | |

Cada endpoint addicional per artista multiplica la fila corresponent.

---

## Dubtes de drets per a l'orquestrador

1. **Deezer**: «The Developer is not authorised either to make any local copy of any Content available through the Services.» (III.4) i «not authorised to use any Content in connection with any artificial intelligence systems.» (III.8). Pot impedir guardar `nb_fan` com a sèrie històrica i fer servir els valors dins d'un model; ús «exclusive… for non-commercial purposes» (II.d). Fonts: https://developers.deezer.com/termsofuse.
2. **Spotify**: «Do not analyze the Spotify Content or the Spotify Service for any purpose» i «creating new or derived listenership metrics, benchmarking, functionality, usage statistics» (III.13); «train a machine learning or AI model» (III.14). https://developer.spotify.com/policy.
3. **YouTube**: «must not store statistics retrieved as Non-Authorized Data for more than 30 days»; «must either delete or refresh the stored data»; sobre derivades «not permitted to use the number of likes… to calculate other metrics». L'històric propi supera 30 dies: confirmar si hi ha alternativa (p. ex. guardar només derivats que no incloguin dades de l'API). https://developers.google.com/youtube/terms/developer-policies.
4. **Last.fm**: cal Pro («required to have an active Pro account»), «small, non-commercial, personal projects only», «Mass harvesting or collection… including the training of AI», «bulk-download… to build or compile a bulk dataset or archive», «temporarily cache». https://www.last.fm/api/tos. L'ús «research» exigeix consentiment previ.
5. **Chartmetric**: «Copy, store, redistribute, or resell any part of the Services;» (Sec. 13) i «Use bots or automated tools to extract data without authorization;» (Sec. 12). Cal llegir el contracte de l'API per veure si permet conservar dades. https://chartmetric.com/terms-of-service.
6. **Soundcharts**: «Any export, sharing, redistribution, caching, or reuse of data obtained from third-party platforms is subject to» els termes de la plataforma tercera (§5.3): hereta les restriccions de Spotify/YouTube. «reserved to an individual use… within the framework of his/her professional activities» (§5.3). https://soundcharts.com/en/terms.
7. **TikTok Research**: elegibilitat limitada a acadèmics o no lucratius independents d'EEA/UK/EUA/Canadà/Brasil. https://developers.tiktok.com/products/research-api/.
8. **Wikimedia**: dades «available under the CC0 1.0 license» [access policy]; cal UA amb contacte («may be blocked without notice»). És la font amb condicions més netes; la limitació és tècnica (llindar de privadesa), no jurídica.
9. **MusicBrainz**: nucli CC0; la resta CC BY-NC-SA 3.0 («Attribution-NonCommercial-ShareAlike»): si el radar es converteix en comercial cal separar-ho. https://musicbrainz.org/doc/About/Data_License.
10. **Bandsintown** robots: `Content-Signal: search=yes, ai-input=yes, ai-train=no`; NPO Radio 2/FunX: `User-agent: GPTBot Disallow: /` (només robots, no termes d'ús).
11. **Pendents de lectura**: termes de GDELT, d'Instagram/Meta, de les agendes de sales, dels diaris i la política de l'API de Google Trends.

---

## Decisions de l'orquestrador sobre drets i ús (2026-12-21)

Interpretació prudent per a un ús personal i no comercial. L'ús personal no dona permisos automàticament. Aquest apartat no és assessorament jurídic.

| Font | Decisió | Motiu |
|---|---|---|
| Wikimedia Pageviews | **S'utilitza**: sèrie històrica i mètriques derivades | Dades obertes de Wikimedia, sense restricció d'emmagatzematge. Cal respectar el límit de ritme: 10 peticions/minut sense contacte al User-Agent. |
| MusicBrainz | **S'utilitza**: identitat, col·laboracions i llançaments | El nucli és CC0. La resta és CC BY-NC-SA, compatible amb un ús no comercial. Si el projecte esdevé comercial, cal revisar-ho. |
| Wikidata | **S'utilitza**: identitat alternativa i títols de Wikipedia | CC0. |
| Deezer | **No s'ingereix** i no es desa res al disc (`NO_CACHE_HOSTS`) | III.4 prohibeix «any local copy» del contingut i III.8 l'ús «in connection with any artificial intelligence systems». Una sèrie de fans o de posicions de llista és una còpia local. Els identificadors de Deezer que surten dels enllaços de MusicBrainz sí que es conserven: són dades de MusicBrainz, no de Deezer. |
| Spotify, YouTube, Last.fm, Instagram, TikTok | **No s'utilitzen** | Prohibeixen mètriques derivades (Spotify III.13), limiten l'emmagatzematge a 30 dies (YouTube), són de pagament (Last.fm Pro) o tenen elegibilitat restringida (TikTok). |
| Chartmetric i Soundcharts | **No s'utilitzen** (de pagament) | Vegeu més avall quan sortiria a compte. |
| GDELT | **Implementat, sense dades avui** | Python rebutja el certificat TLS del servidor («unable to get issuer certificate»). No s'ha desactivat la verificació. Abans, des de `curl`, va respondre gairebé sempre HTTP 429. Només es desen metadades (títol, URL, domini, data). Termes no verificats. |

### Mesures reals del 21 de desembre de 2026 [MESURAT]

| Font | Peticions | Resultat |
|---|---|---|
| Wikimedia per article | 52 peticions, 0 errors (a 6,1 s/petició); abans, 1 resposta 429 amb un ritme més ràpid | 104.939 dies de visites de 19 artistes (2019-01-01 → 2026-12-20). Amb els artistes descoberts, 116.324. |
| MusicBrainz | Unes 80 peticions; aproximadament la meitat han fallat (503 «server busy», temps d'espera, error de TLS) | 1.629 crèdits i llançaments de 33 artistes. 13 artistes nous descoberts per col·laboració. |
| Wikidata | 80 peticions, 4 errors 429 a 1 s/petició; cap error a 2,5 s/petició | Identitat de 20/20 llavors (2 fixades a mà: Quevedo i Beny Jr, que eren ambigus). |
| GDELT | 2 des de Python (TLS) i unes 10 des de `curl` (9 respostes 429) | 0 articles. |

### Quan sortiria a compte una eina de pagament

Chartmetric (des de 40 USD/mes el panell, o 0,01 USD per petició a l'API) i Soundcharts (des de 50 USD/mes) ja ofereixen oients per ciutat, descobriment i sales, que és exactament el que el radar gratuït no pot fer. Si l'objectiu fos triar artistes per a una sala concreta de Barcelona aquest mes, una subscripció d'un mes al panell de Chartmetric seria més pràctica que aquest radar. La part pròpia continua aportant tres coses: el registre prospectiu de prediccions amb data i versió (per saber si els senyals encerten), l'explicació amb evidències datades i fonts, i el control de biaixos (homònims, informació futura, pics aïllats). Cap de les dues eines s'ha provat: caldria llegir el contracte de l'API, que no s'ha pogut verificar.
