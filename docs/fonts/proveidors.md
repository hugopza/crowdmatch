# Fonts oficials i proveïdors: viabilitat del recompte |A ∩ B|

Data de la investigació: 2026-12-20. Autor: Agent 3. Cost: 0 €. Cap compte creat, cap credencial enviada, cap llista de seguidors descarregada, cap identitat de seguidor registrada.

Etiquetes d'evidència: **[DOC]** documentació primària llegida avui · **[VENEDOR]** afirmació comercial o observació del proveïdor · **[MESURAT]** comprovat per mi avui · **[INFERIT]** deducció meva · **[NO ACCESSIBLE]** no s'ha pogut llegir.

## 1. Veredicte

**Avui no hi ha cap font admissible que doni un recompte verificable de comptes que segueixen alhora dos perfils públics de tercers.** Estat del contracte per a Waka i Papi Gavi: **No verificable**.

Els tres motius, per ordre de pes:

1. **Via oficial: no existeix.** L'API de Meta només dona el total de seguidors (`followers_count`) d'un compte professional aliè; no té cap aresta que llisti seguidors ni cap operació d'intersecció. [DOC]
2. **Via 1 (recompte directe d'un proveïdor): només estimacions.** Influencers.club, Modash, HypeAuditor i Yoloco retornen percentatges «estimats» o sense metodologia publicada; cap acredita origen, cobertura ni seguiments reals. [DOC] + [VENEDOR]
3. **Vies 2 i 3 (llistes): Instagram no serveix llistes completes de tercers, i els mateixos proveïdors ho diuen.** GetSocialAPI: «rather than a guaranteed complete list»; en comptes verificats, una sola pàgina d'uns 50 seguidors sense cursor. Un actor d'Apify: uns 25 en verificats, i en no verificats «fewer profiles than the count displayed». A més, tots obtenen les dades amb accés automatitzat, que les condicions d'Instagram prohibeixen sense permís exprés. [VENEDOR] + [DOC]

Límit del veredicte: **no he executat cap prova contra cap proveïdor** (calia crear compte). Que les llistes siguin incompletes és, doncs, afirmació concordant de quatre venedors independents, no una mesura meva. El que sí que és ferm és que cap font *acredita* completesa, i el contracte exigeix acreditació, no absència de prova en contra.

El màxim assolible avui, amb cost i amb risc de condicions, és l'estat **Parcial** («s'han observat N coincidències, total desconegut»). Vegeu la secció 6.

## 2. Taula de fonts

| Font | Què retorna | Seguiments reals? | Cobertura declarada | IDs estables | Comptes grans / subconjunt | Preu i prova gratuïta | Com obté les dades | Serveix per a «Verificat»? |
|---|---|---|---|---|---|---|---|---|
| Meta Graph API · IG User / Business Discovery (v27.0) | Només `followers_count`, `media_count`, mitjans | Total agregat, cap llista | — | Sí (del compte, no dels seguidors) | Només comptes Business/Creator; sense dades si hi ha restricció d'edat | Gratuït; cal app, token i permisos | Oficial | **No**: ni llista ni intersecció |
| Meta Creator Marketplace API | Filtre de creadors que «overlaps» amb una audiència personalitzada pròpia | No es documenta | No es documenta | — | — | Cal `ads_management` i compte publicitari propi | Oficial | **No**: és un filtre, no retorna cap recompte ni percentatge |
| Meta Content Library / API | Publicacions i comptes públics per a recerca | Cap dada de seguiment trobada | Comptes amb ≥100 o ≥1.000 seguidors segons versió | — | — | Només investigadors acceptats, entorn tancat, sense descàrrega | Oficial | **No** (i no és per a ús comercial) |
| Influencers.club · audience overlap | `estimated_shared_rate`, `estimated_unique_rate` (0–1), `estimated_unique_audience` | **No**: la metodologia parla d'«engagers» extrapolats | No declarada | `user_id` del creador | No documentat | 1 crèdit per petició (2–10 creadors); plans des de 249 USD/mes; camp `trial_searches_left` | «public sources», no detallat | **No**: estimació |
| Modash · audience overlap | `overlappingPercentage`, `uniquePercentage`, `totalUniqueFollowers` | No es diu | No declarada | `userId` del creador | No documentat | 1 crèdit per petició | No es diu | **No**: percentatge, metodologia no publicada |
| HypeAuditor · audience overlap | «number and percentage of shared followers» al tauler | No es diu | No declarada | — | No documentat | Pla Basic (2 perfils), Pro fins a 15 | No es diu | **No**: sense metodologia ni avís de cobertura |
| Yoloco · audience overlap | «Estimation the unique coverage», matriu de percentatges | **No**: el mateix producte es descriu com a estimació | No declarada | — | Fins a 55 perfils | «Try for free», preu no llegit | No es diu | **No**: estimació |
| GetSocialAPI · followers | Llista paginada (50 per pàgina) | Sí, files reals | **«rather than a guaranteed complete list»** | `pk` numèric | Verificats: ~50 seguidors, sense cursor | 29 USD/mes per 10.000 peticions; 49 USD/mes per 50.000; 100 crides gratuïtes | Infraestructura pròpia; l'origen documentat és `friendships/{id}/followers/` | **No**: cobertura no garantida pel mateix venedor |
| HikerAPI · followers i cerca dins de seguidors | Llista paginada; cerca per nom | Sí, files reals | No declarada | Sí | No documentat | 1 USD per 1.000 peticions (0,60 a volum); 100 peticions gratuïtes | **«managed account pool»** | **No**: negatius no fiables (vegeu 3.5) |
| Actors d'Apify (tres llegits) | Llista paginada | Sí, files reals | «a maximum, not a guaranteed total» | `userId` / `id` numèric | Verificats: ~25 sense cursor; no verificats: menys que el comptador | 0,60–2,10 USD per 1.000 files | «No login» per a l'usuari; mètode no explicat | **No** |
| Gramlens (extensió, referència) | Llista local des de la sessió de l'usuari | Sí | Admet que les llistes de tercers acaben per sota del comptador | — | ~8.000–9.000 per execució; verificats, cap llista | — | Sessió pròpia de l'usuari | **No** (i exigeix sessió, exclosa per la condició 5) |
| Lookfluence (informe previ) | Veredicte qualitatiu sobre «likes» | **No**: interaccions | Declara cobertura insuficient | — | — | — | — | **No** |

## 3. Evidència

### 3.1 Meta: API oficials

- **IG User, v27.0** — <https://developers.facebook.com/docs/graph-api/reference/shadow-ig-user/>. Camps: `followers_count` («Active follower count of the user»), `follows_count`, `business_discovery`, etc. Arestes: `media`, `insights`, `stories`, `tags`, `agencies`… **Cap aresta de seguidors.** [DOC]
- **Business Discovery** — <https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/business_discovery>. «Allows you to get data about other Instagram Business or Creator IG Users.» Retorna `followers_count`, `media_count` i mitjans. «Data about age-gated Instagram Business IG Users will not be returned.» Cal token d'usuari de Facebook amb `instagram_basic`, `instagram_manage_insights`, `pages_read_engagement`. [DOC]
  - Utilitat real: donaria el **total exacte** de cada perfil si tots dos són comptes professionals. Serviria per a la condició 4 del contracte (total exacte), mai per a la intersecció.
- **Creator Marketplace API** — <https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-facebook-login/creator-marketplace.md>. `custom_audience_id`: «to filter creators whose follower base overlaps with the specified audience». És l'única funció oficial que toca el concepte de solapament. No retorna cap xifra, exigeix `ads_management` i una audiència personalitzada del compte publicitari propi, i no admet com a entrada «els seguidors de la sala X». [DOC]
- **Meta Content Library** — <https://transparency.meta.com/researchtools/meta-content-library/> i guies a `developers.facebook.com/docs/content-library-and-api/`. Les pàgines només m'han retornat el títol [NO ACCESSIBLE en cos complet]; pels fragments del cercador: inclou comptes públics per sobre d'un llindar de seguidors, l'accés és per a investigadors i «Downloading of Facebook and Instagram data from the Content Library API by any means is not permitted». No he trobat cap camp de llista de seguidors. [DOC parcial]
- **DSA (art. 40) i portabilitat (RGPD art. 20, DMA).** No consultat avui en font primària. [INFERIT]: l'accés DSA és per a investigadors acreditats i recerca de riscos sistèmics, no per a un ús comercial; la portabilitat només cobreix les dades del mateix titular, és a dir, cada propietari podria exportar *la seva* llista, cosa que la condició 1 del producte exclou.

### 3.2 Condicions d'Instagram

La pàgina oficial <https://help.instagram.com/581066165581870> només retorna «Help Center» sense JavaScript [NO ACCESSIBLE]. Text extret de la còpia versionada d'Open Terms Archive (`OpenTermsArchive/pga-versions`, `Instagram/Terms of Service.md`, darrer canvi del fitxer 2026-11-23) [DOC, via arxiu]:

> «You can't attempt to create accounts or access or collect information in unauthorized ways. This includes creating accounts or accessing or collecting information in an automated way without our express permission, regardless of whether such automated access or collection is undertaken while logged-in to an Instagram account.»

Conseqüència: tota llista de seguidors obtinguda per un tercer de manera automatitzada, amb sessió o sense, queda fora del que Instagram permet. Això afecta **tots** els proveïdors de llistes de la taula.

### 3.3 Proveïdors de recompte directe (via 1)

- **Influencers.club** — esquema: <https://docs.influencers.club/openapi/audience-overlap/creators_audience_overlap_create>. [DOC]
  - `estimated_shared_rate`: «Estimated share of this creator's audience shared with the others, 0-1.»
  - `estimated_unique_rate`: «Estimated share of this creator's audience not shared with the others, 0-1.»
  - `estimated_unique_audience`: «Estimated audience across every compared creator, each audience member counted once.»
  - `followers_count`: «The creator's follower count the overlap was computed from.»
  - **Semàntica amb més de dos creadors:** «shared with the others» vol dir amb *qualsevol* dels altres. Amb sala + 3 artistes, la taxa de la sala és la unió dels tres solapaments, no cap parella. Només una petició de 2 creadors dona una xifra per parella; la condició 6 del producte no es pot aprofitar.
  - Metodologia — <https://data.influencers.club/audience-analytics.html>: «Audience estimates are extrapolated from public engagement signals», a partir d'entre 1.000 i 10.000 «engagers» per creador, «not the silent majority that follows and never engages». La pàgina comercial <https://influencers.club/influencer-api/audience-overlap/> diu, en canvi, «Share also following at least one other creator». Contradicció no resolta entre documents del mateix venedor. [VENEDOR]
  - Cap enter de comptes compartits; només taxes. Reconstruir-lo multiplicant està prohibit pel contracte.
- **Modash** — <https://docs.modash.io/products/discovery_api/openapi_doc/discovery/instagram/instagramcontroller_influencersaudienceoverlap>. `overlappingPercentage`: «The percent of followers that overlap with at least one other influencer». Nota del document: el primer perfil es compara amb cadascun dels altres, i amb 3 o més `totalUniqueFollowers` deixa de ser l'audiència única combinada. Cap paraula sobre mostreig o cobertura; l'article d'ajuda de metodologia dona 404. [DOC] + [NO ACCESSIBLE]
- **HypeAuditor** — <https://help.hypeauditor.com/en/articles/6281325-audience-overlap>. Mostra nombre i percentatge de seguidors compartits, sense metodologia, sense límits de mida i sense avisos de precisió. Una xifra entera sense origen declarat no supera la condició 1 del contracte. [DOC]
- **Yoloco** — <https://yoloco.io/products/audience-intersection> dona temps d'espera esgotat des d'aquí; llegida la còpia d'arxiu del 2026-05-21. Subtítol del producte: «Estimation the unique coverage among influencers»; «Compare the percentage of overlapping audiences». Cap metodologia. [VENEDOR, via arxiu]

### 3.4 Proveïdors de llistes (via 2)

- **GetSocialAPI** — <https://getsocialapi.com/blog/instagram-followers-api-export/> (publicat 2026-10-30; llegit amb un lector de pàgines perquè la connexió directa esgotava el temps) i <https://getsocialapi.com/docs/api/instagram/user/get_followers/>. [VENEDOR]
  - «Exports cover the follower data the endpoint makes available, rather than a guaranteed complete list.»
  - «On verified accounts Instagram exposes approximately one page of 50 followers, without a continuation cursor; the name filter is ignored.»
  - «Follower lists can change while an export is running, so cursor pagination alone does not guarantee a fixed snapshot or complete coverage.»
  - Identificador: `pk` numèric. Origen documentat: «Upstream: `friendships/{id}/followers/`». [INFERIT]: és un punt d'accés intern d'Instagram que demana sessió; el venedor diu «No cookies. No accounts» referint-se al client, no a ell mateix.
  - Preus: Basic 29 USD/mes (10.000 peticions), Mini 49 USD/mes (50.000), 100 crides gratuïtes. Retenció i condicions legals: no llegides.
- **HikerAPI** — <https://hikerapi.com/help/about>, <https://hikerapi.com/pricing>, <https://api.hikerapi.com/openapi.json>. «managed account pool with automatic recovery»; 1 USD per 1.000 peticions (0,60 a volum); 100 peticions gratuïtes; errors 400/403/404 es cobren. Cap declaració de cobertura. Condicions d'ús: 404. [DOC] + [VENEDOR]
- **Apify** [VENEDOR]
  - `scraping_solutions/instagram-scraper-followers-following-no-cookies`: verificats i alguns perfils d'empresa «may return only an initial page of approximately 25 followers without a usable pagination cursor»; en no verificats «Instagram can still expose fewer profiles than the count displayed in the app»; el límit és «a maximum, not a guaranteed total». 0,60–0,85 USD per 1.000.
  - `instaprism/instagram-followers-scraper`: «Some accounts show inflated follower counts. The actual accessible list may be smaller.» Des d'1,50 USD per 1.000.
  - `myagizm/instagram-followers-scraper-v2`: `userId` «Numeric account ID (stable if the handle changes)»; execucions d'uns 10 minuts; recomana mostrejar. Des de 2,10 USD per 1.000.
- **Gramlens** — <https://gramlens.com/blog/instagram-follower-lists-incomplete>. Diu que el 9 de setembre de 2026 Instagram va canviar l'API web de llistes; que les llistes d'altri acaben per sota del comptador; que una execució s'atura cap a 8.000–9.000 perfils; que un compte de prova d'uns 1.053 seguidors va retornar 1.002, 1.006 i 1.015 en tres intents; i que els comptes verificats no retornen llista. Tot són observacions del venedor, sense font d'Instagram. No he trobat cap article oficial d'Instagram que ho confirmi ni ho desmenteixi. [VENEDOR]

### 3.5 Via 3: llista de A i comprovació «X segueix Y?» per membre

No hi ha cap punt d'accés de tipus `friendship(X, Y)` per a tercers: l'especificació d'HikerAPI no en té cap. [MESURAT sobre el document OpenAPI]

El substitut existent és la **cerca per nom dins dels seguidors de B**, que cobriria membres privats (un compte privat també apareix a la llista de seguidors de B). Però:

- HikerAPI, `/g2/user/followers/search`: «Instagram can return nothing for such a username even when that account is a follower.» Un resultat buit **no demostra** que X no segueixi B. [DOC]
- GetSocialAPI: el paràmetre `query` «works on unverified accounts»; en verificats «the name filter is ignored». [VENEDOR]
- La cerca és per nom, no per identificador: cal comparar el `pk` del resultat, i el nom del membre viatja al proveïdor.
- L'alternativa inversa (cercar B dins dels seguits de cada membre) no veu els membres privats.

Resultat: la via 3 pot produir coincidències positives demostrables, mai un total ni un zero. Sostre: **Parcial**.

### 3.6 Informe de Lookfluence

Informe compartit pel promotor (enllaç no publicat), llegit avui («Checked: Dec 20, 2026»). [MESURAT]

- Analitza **«likes»** en publicacions del 4 de novembre al 10 de desembre de 2026. No esmenta seguidors.
- Veredicte qualitatiu: «Little overlap. Few people engage with both.»
- Omet les dues proporcions: «@wakasabadell has a very large audience, and we only see part of it. A number here would read too low.» El mateix per a @agavilanyt.
- Avís: «the overlap may show lower than it really is.»

**Dona suport a:** que entre les persones que han fet «like» recentment, i dins de la part que l'eina ha vist, hi ha poca coincidència.
**No dona suport a:** cap recompte de seguidors compartits, cap percentatge, ni que hi hagi zero seguidors en comú. Fer «like» i seguir són conjunts diferents, i la mateixa eina declara cobertura parcial.

## 4. Perfils de prova

Comprovat sense iniciar sessió, amb una sola petició a cada pàgina pública de perfil (resposta 200, metadades `og:`). [MESURAT, 2026-12-20]

| Identificador | Nom mostrat | Total públic | Precisió | Verificat |
|---|---|---|---|---|
| `@wakasabadell` | «Waka Sabadell Festivals» | 43K seguidors · 184 seguits · 109 publicacions | **Arrodonit** (milers) | No determinat |
| `@agavilanyt` | «Papi Gavi» | 799K seguidors · 3.633 seguits · 1.265 publicacions | **Arrodonit** (milers) | No determinat |

- Els identificadors corresponen als noms esperats. Per a Papi Gavi ho reforcen fitxes biogràfiques de tercers que lliguen el nom amb `agavilanyt` i El canal de Gavi. Per a Waka, el nom mostrat inclou «Festivals» i la premsa informava el febrer de 2026 d'un tancament previst de la sala a l'abril: convé que el promotor confirmi que és el perfil que vol mesurar. Una pàgina de tercers sense data parlava de més de 55.000 seguidors; el valor d'avui és 43K.
- **Verificació:** l'HTML públic sense sessió no exposa la insígnia, i HypeAuditor retorna 403. No l'afirmo en cap sentit.
- **Totals exactes:** no disponibles sense sessió. Cap dels dos totals serveix per a la condició 4 del contracte.

**Més risc de cobertura parcial: `@agavilanyt`.** [INFERIT] És 18 vegades més gran, supera de molt el sostre d'uns 8.000–9.000 per execució que descriu Gramlens, i amb 799K seguidors és el candidat a tenir insígnia, cas en què els venedors descriuen entre 25 i 50 seguidors visibles i cap cursor. Waka tampoc no queda lliure de risc: 43K també supera aquell sostre. La primera comprovació ha de ser sobre `@agavilanyt`.

## 5. Bloquejos exactes

1. **No hi ha operació oficial d'intersecció ni de llista de seguidors de tercers.** Bloqueig definitiu dins de l'API de Meta.
2. **Cap proveïdor de recompte directe publica origen ni cobertura**, i els que publiquen metodologia diuen que estimen. Incompleix la condició 1 del contracte.
3. **Cap proveïdor de llistes acredita completesa**; dos la neguen explícitament. Sense això, les condicions 1 i 4 del contracte no es poden complir, encara que la paginació acabi neta.
4. **Total exacte desconegut**: els totals públics són arrodonits (43K, 799K). Business Discovery el podria donar, però exigeix una app de Meta amb token i que tots dos perfils siguin professionals.
5. **Coherència temporal (condició 5 del contracte):** cap font ofereix un marcador de revisió de la llista. GetSocialAPI admet que la llista canvia durant l'exportació.
6. **Condicions d'Instagram:** tota recollida automatitzada sense permís exprés està prohibida, amb sessió o sense. Els proveïdors de llistes hi depenen. Xoca amb la condició 5 del producte.
7. **No s'ha pogut mesurar res contra cap proveïdor**: totes les proves gratuïtes demanen crear un compte, cosa que tenia vetada.
8. **Privadesa:** en les vies 2 i 3 el proveïdor rep els dos identificadors de perfil (i a la via 3, el nom de cada membre). Retenció no documentada en cap dels llegits.

## 6. Opcions de desbloqueig

Ordenades de més barata a més cara. Cap no porta a «Verificat» per a tercers.

| # | Pas concret | Cost | Què demostraria | Què no demostraria | Condicions d'Instagram |
|---|---|---|---|---|---|
| 1 | Preguntar per escrit a Influencers.club, Modash i HypeAuditor: «el solapament surt de llistes completes de seguidors o d'una mostra? quina cobertura per a un compte de 799K?» | 0 € | Si algun acredita llistes completes, reobre la via 1 | Res fins que hi hagi resposta escrita i verificable | Sense impacte |
| 2 | Crear un compte de prova a GetSocialAPI o HikerAPI (100 crides gratuïtes, sense targeta) i fer **dues** crides sobre `@agavilanyt`: informació del perfil (insígnia i total exacte) i primera pàgina de seguidors, mirant només si hi ha cursor de continuació. Registrar només agregats | 0 € i un compte nou | Si la llista de B és paginable o queda tallada a la primera pàgina. Si queda tallada, la via 2 mor amb dues crides | Completesa. Un cursor present només diu que hi ha més pàgines | El proveïdor fa recollida automatitzada: fora de les condicions. Decisió de l'usuari |
| 3 | Si el pas 2 mostra cursor: llista de Waka (unes 860 peticions a 50 per pàgina) i cerca per nom de cada membre dins dels seguidors de B (unes 43.000 peticions) | Uns 49 USD (pla Mini) o uns 44 USD a HikerAPI | Coincidències positives individuals: estat **Parcial** | El total i el zero: una cerca buida no prova res, i la llista de Waka tampoc no és completa | Fora de les condicions. Envia noms de membres al proveïdor |
| 4 | Dues llistes amb un proveïdor: unes 860 + unes 16.000 peticions, o uns 842.000 registres a Apify | 49 USD/mes a GetSocialAPI; entre 500 i 1.800 USD a Apify | Una intersecció observada entre dues captures incompletes: **Parcial** | El total. El venedor mateix nega la completesa | Fora de les condicions |
| 5 | App de Meta amb Business Discovery per als totals exactes | 0 € i revisió de l'app | El denominador exacte de cada perfil, si són professionals | Res sobre la intersecció | Conforme |
| 6 | Cooperació dels propietaris: cada compte exporta la seva llista amb l'eina oficial de descàrrega de dades | 0 € | Dues llistes completes d'origen oficial; l'única via que podria arribar a «Verificat» | — | Conforme, però incompleix la condició 1 del producte (cap dependència dels propietaris) i no val per a parelles arbitràries |

**Recomanació:** fer el pas 1 (gratuït i sense risc) i, només si l'usuari accepta el risc de condicions, el pas 2, que amb dues crides confirma o descarta la via de llistes per al perfil de més risc. No gastar res en els passos 3 i 4 abans de tenir el resultat del pas 2: el seu sostre és «Parcial» i el producte necessita un nombre defensable.

Capacitat demostrada avui: **zero comparacions completes i fiables al dia.** Cost i durada per comparació verificada: no es poden determinar.
