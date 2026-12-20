# Extensions d'Instagram: què fa realment el codi (anàlisi estàtica)

Data: 2026-12-20. Fase 2 de CrowdMatch.

Mètode: s'han baixat els paquets CRX públics des de la URL d'actualització de Google. Només s'han llegit com a text. No s'han instal·lat, carregat ni executat, ni s'ha iniciat sessió enlloc. El contingut s'ha tractat com a dades no fiables. No es copia cap codi al projecte: només es descriu. Els paquets es van desar en un directori temporal fora del projecte.

Etiquetes: **[codi]** llegit al codi enviat · **[proveïdor]** afirmació del venedor (`docs/fonts/extensions.md`) · **[inferit]** deducció meva, no comprovada.

Referències `fitxer:línia:columna`. Gramlens `content.js` està minificat en 4 línies, així que la columna és la que localitza. Versions: Gramlens 2.0.3, Intersector 1.10.

## 1. Resum

1. Totes dues utilitzen el mateix endpoint intern: `GET /api/v1/friendships/{id}/followers/` amb paginació per cursor `max_id`. Cap fa servir una API oficial. **[codi]**
2. Cap té operació «X segueix Y» entre dos tercers, ni cerca dins d'una llista de seguidors. **[codi]** Gramlens només comprova si **el visitant** segueix un compte (`friendships/show`). Això no serveix per a CrowdMatch.
3. El límit de ~8.000-8.500 per execució **no surt d'un topall de llista al codi**. El que hi ha és un pressupost diari d'unes 350 peticions pròpies de l'extensió (secció 3.4). **[codi]** Que 350 pàgines de ~25 usuaris donin ~8.750 és una **[inferit]** meu: lliga amb el que diu el proveïdor, però el tamany de pàgina real el fixa el servidor i no s'ha mesurat.
4. L'ordre de la llista no està definit enlloc del codi. Gramlens envia un `rank_token` aleatori per llista. **[codi]** Un prefix visible no es pot assumir representatiu. Ho retoco a la secció 5.
5. Gramlens detecta llistes parcials comparant el recompte recollit amb el total del perfil, i llegeix un senyal del servidor (`should_limit_list_of_followers`). Intersector no detecta res. **[codi]**

## 2. Intersector for Instagram (36 KB, sense minificar)

### 2.1 Permisos [codi]
`manifest.json`: permisos `cookies`, `tabs`, `activeTab`, `storage`. Hosts `https://www.instagram.com/*`, `*.cdninstagram.com`, `*.fbcdn.net`. Cap host propi: l'extensió **no té cap domini remot** al manifest.

### 2.2 Endpoints i paginació [codi]
- `content.js:296-298`: `GET https://www.instagram.com/api/v1/friendships/{userId}/{followers|following}/?count=50[&max_id=…]`, amb capçalera `x-ig-app-id`. Un comentari al fitxer diu que l'endpoint antic de GraphQL amb `query_hash` «ara només retorna un recompte».
- Resolució de nom a id: `content.js:85-86` i `232-233`, `GET /web/search/topsearch/?query=<usuari>`.
- També `api/v1/users/{id}/info/` (`:383`) i `users/web_profile_info/` (`:403`) per comprovar si un compte existeix. Accions de seguir/deixar de seguir amb `POST friendships/create|destroy` (`:259-260`). Aquestes dues darreres no ens interessen.

### 2.3 Ritme, límits i reintents [codi]
- Pausa entre pàgines: 800 ms + aleatori fins a 700 ms, és a dir 0,8-1,5 s (`content.js:285-290`). Mida de pàgina demanada: 50.
- **No hi ha topall de pàgines, ni de seguidors, ni reintents, ni retrocés (backoff).** Un error HTTP aborta la tirada (`:304-308`).
- Condició de final: `next_max_id` buit (`:335`, `:351`). No compara amb cap total del perfil.

### 2.4 Llistes parcials [codi]
- Camí d'interseccions de diversos comptes (`content.js:117-153`): si una petició falla, el bucle fa `break` i **la llista parcial es desa igualment** a `followersData`. L'error només s'afegeix a una llista de missatges (`errors`). L'intersecció es calcula sobre aquesta llista parcial sense marcar-la. És el cas pitjor per a CrowdMatch: resultat que sembla complet i no ho és.
- Camí de la pròpia llista (`fetchFriendshipList`, `:339-363`): aquí sí que no retorna mai una llista parcial, perquè llança error.
- No ordena ni mostreja. Desa en un `Map` per nom d'usuari, de manera que elimina repetits entre pàgines (`:124-126`, `:353-355`). Conserva l'ordre d'arribada.

### 2.5 Emmagatzematge i enviaments [codi]
- `chrome.storage.local`: `lastResults`, `lastStatus`, `savedUsernames`, `unfollowerTracker`, `followAnalysis` (`popup.js`, `content.js:446`, `:546`, `:615`).
- No hi ha cap `fetch` cap a un domini que no sigui instagram.com al codi llegit. **Coincideix amb [proveïdor]** («no data is transmitted»). No s'ha fet una cerca exhaustiva de `XMLHttpRequest`/`sendBeacon` a `popup.js`; la conclusió és **[codi] parcial**.
- Fa servir la galeta `ds_user_id` i `csrftoken` de la sessió (`content.js:219`, `:226`) i el background llegeix la galeta `sessionid` només per saber si hi ha sessió (`background.js`).

### 2.6 «X segueix Y»?
No. Només calcula la intersecció local de les llistes baixades. [codi]

## 3. Gramlens (1,0 MB, minificat)

### 3.1 Permisos i servidors [codi]
- `manifest.json`: `storage`, `unlimitedStorage`, `activeTab`, `tabs`, `identity`, `scripting`, `sidePanel`, `declarativeNetRequestWithHostAccess`. Hosts: `www.instagram.com`, `*.cdninstagram.com`, `*.fbcdn.net`, `*.gramlens.com`, `*.ingest.us.sentry.io`. Una regla DNR canvia la capçalera `cross-origin-resource-policy` de les imatges d'Instagram (`rules/cors_fix.json`).
- Dominis que apareixen al codi: un Supabase propi (`icfquijrlpcazuhqcmcn.supabase.co`, a `content.js`, `sidepanel.js`, `chunks/supabase.js`), Google Analytics (`sidepanel.js:209`, endpoint `mp/collect`) i Sentry.
- **Configuració remota**: `content.js:3:19090` (funció `Ke`) fa una lectura a la taula `app_config` del Supabase per obtenir `instagram_query_hashes`, `instagram_app_id`, els `doc_id` de GraphQL, `list_pacing`, `list_budget` i `actions_pacing`. Aquests valors **sobreescriuen** els per defecte. Conseqüència: els ritmes i límits d'avui poden ser diferents dels que mostra el codi enviat, i els pot canviar el venedor sense actualitzar l'extensió. **[codi]**

### 3.2 Endpoints [codi]
`content.js:1:1451-2326` (taula de constants):
- Llistes: `/api/v1/friendships/{id}/followers|following/` amb `count=200`, `search_surface=follow_list_page` i `max_id` (`content.js:3:13714`, funció `La`). També conserva un camí antic GraphQL (`/graphql/query/` amb `query_hash` i mida 50), amb 4 hashes a la mateixa taula. Els checkpoints antics amb cursor GraphQL es descarten i es reprèn des del principi (`content.js:4:17031`).
- Total esperat del perfil: `web_profile_info` i GraphQL `PolarisProfilePageContentQuery` (`doc_id` per defecte, canviable remotament).
- `friendships/show/{id}` (`FRIENDSHIP_SHOW`; `getViewerFollows`, `content.js:3:15150`): retorna només si **el visitant** segueix el compte.
- Altres: `media/{id}/likers`, comentaris, `feed/user`, `reels_media`, i mutacions GraphQL de like, follow i comentari (accions d'automatització, plans de pagament). Fora d'abast per a nosaltres.

### 3.3 Mida de pàgina [codi + inferit]
- Demana 200 per pàgina. Una constant del codi estima 25 per a seguidors i 200 per a seguits per `friendships`, i 50 per a GraphQL (`content.js:1:2326`, objecte amb `friendships:{followers:25,following:200}`). La mida real es llegeix de `page_size` a la resposta (`:3:14481`).
- **[inferit]** Que la constant sigui 25 per a seguidors i 200 per a seguits suggereix que el servidor retorna pàgines molt més petites que 200 per a seguidors. No s'ha mesurat.

### 3.4 Ritme, pressupost i límits [codi]
- Retard base entre pàgines: 5 s amb dispersió ±30 % (`REQUEST_DELAY_MS:5e3`, `DELAY_JITTER:.3`; `getRandomDelay`, `:3:15991`). Hi ha un mòdul de «ràfegues» amb pausa mínima de 15 s (`FLOOR_SECONDS`) i fins a 5 peticions seguides, però en el codi llegit aquesta configuració sembla pensada per a les accions, no per a llistes. **[inferit]**
- **Pressupost diari autoimposat**: `DAILY_CEILING:350` peticions per 24 h amb `SAFETY:.9` i bloqueig actiu de 24 h (`content.js:1:3041`; funció `ao`, `:89545`). Si el volum previst per a la tirada (pàgines necessàries) més l'ús de 24 h supera 350 × 0,9 = 315, el veredicte és «over_budget» i espera. El sostre es **rebaixa per compte** al mínim de peticions que hi havia hagut quan Instagram va bloquejar (`ceilingSource:"personal"`). Es pot sobreescriure remotament (`list_budget`).
- Aritmètica **[inferit]**: 350 peticions × ~25 usuaris ≈ 8.750 usuaris/dia, que quadra amb «8.000-8.500 per execució» dit pel proveïdor. Per tant el «límit d'Instagram» que anuncien **és, almenys en part, el seu propi pressupost de seguretat**, calibrat a partir de bloquejos observats. No he trobat al codi un topall dur del servidor, però tampoc el puc descartar: el servidor podria tallar igualment.
- Topalls de pàgines: `MIN_PAGES:2000`, `MAX_PAGES:40000`, `EMERGENCY_MAX_USERS:50000`, pressupost = (total esperat × 1,3 + 10.000) / mida de pàgina, ajustat a [2.000; 40.000] (`Oe`, `:3:15587`). El topall pràctic és, doncs, el pressupost diari, no aquest.
- Pla gratuït: 500 registres, aplicat amb `runtimeMaxUsers` / `maxUsers` (`:3:29514`, talla la darrera pàgina). **[codi]** Coincideix amb [proveïdor].

### 3.5 Reintents i errors [codi]
- Fins a 3 reintents per pàgina (`MAX_RETRIES:3`) amb retrocés exponencial de base 2 s (2 s, 4 s, 8 s, amb dispersió), només per errors de xarxa o recuperables (`:3:25665`).
- Classifica 401/403 com a «cal sessió», 429 i marques de cos com a límit de taxa, `checkpoint_required` i `feedback_required` com a bloqueig del compte (`:1:43062`). En un bloqueig desa la marca (tipus, peticions fetes i d'últimes 24 h) i atura la tirada. La resta de la llista queda guardada.
- Escales de retrocés per a les accions: 300 s, 900 s, 3.600 s, 21.600 s (`sidepanel.js:209`, `BACKOFF_STEPS_SECONDS`). Només per a automatització.
- Reprèn amb checkpoint (cursor, usuaris ja vists); si el cursor caduca, reinicia una vegada i reprodueix (`MAX_CURSOR_RESTARTS:1`, `REPLAY_MARGIN_PAGES:20`).

### 3.6 Com decideix que una llista ha acabat i si és parcial [codi]
Ho decideix `content.js:3:27948` i `:3:33695`:
- Final normal: no hi ha `next_max_id` (`hasNextPage` fals, `:3:14481`) o s'arriba al total esperat.
- **Parcial detectada** (`truncatedBy`): `users` (topall d'usuaris del pla), `pages` (pressupost de pàgines), `stale` (el cursor no avança o 40 pàgines seguides sense cap usuari nou, `STALE_PAGE_STREAK:40`), `short` (la llista acaba amb menys del 90 % del total del perfil, `SHORT_LIST_RATIO:.9`) i `limited` (igual que `short`, però el servidor ha enviat `should_limit_list_of_followers:true`).
- Error explícit si la llista torna buida tot i que el perfil declara seguidors (`:3:27948`).
- **Passades múltiples**: si després de recórrer la llista falten usuaris respecte del total, torna a llegir-la fins a `DEFAULT_PASSES:4` (màxim 12) i fusiona per ID (`:3:33175`, `:3:33695`). Això implica que dues lectures de la mateixa llista no retornen el mateix conjunt. **[inferit]** El venedor ho diu també: «lists change while a run is going».
- Missatge a la UI per a comptes verificats grans: «the platform makes only part of the follower list available to any viewer. Collection will stop early» (`_locales/en/messages.json`, clau `parseTab_verifiedLimitedNotice`). **Coincideix amb [proveïdor]** i amb el senyal `limited` del codi.

### 3.7 Ordre i mostreig [codi + inferit]
- No ordena ni mostreja el que descarrega. Desa per ID únic i conserva l'ordre d'arribada (`:3:14481`, `Ra`).
- Per a cada llista genera un `rank_token` aleatori (UUID) i el reenvia a partir de la segona pàgina (`:4:17031`, `:3:13714`). **[codi]** Això és el que fa el client web d'Instagram. No he trobat cap comentari ni text que digui en quin ordre torna el servidor. **L'ordre és, per al que he llegit, indefinit.**
- L'opció «ordre» a la UI és per a l'ordre d'execució de les accions, no de la llista (`actions_order`).

### 3.8 Emmagatzematge i enviaments [codi]
- Local: `chrome.storage.local` per a checkpoints, sessió de parsing, ledger i marques de bloqueig; IndexedDB (`snapshots`, `snapshot_chunks`) per a les llistes (`background.js`, funcions `z` i `B`). Coincideix amb [proveïdor].
- Supabase (`sidepanel.js:209`): `parse_metadata` (id, user_id, tipus, nombre d'usuaris, recompte de detallats, si està completa, data) i `list_request_events` (telemetria de ritme). **No hi ha noms d'usuari dels seguidors en aquests camps.** Altres taules: `subscriptions`, `analyse_views`, `pricing_plans`, `app_config`, `instagram_profiles`, `parsing_results` (aquestes dues amb nom d'usuari i avatar, a `sidepanel.js:59`, visiblement per a una «importació des del núvol» antiga), `automation_tasks` i `comment_templates` (`chunks/actionsStore.js`). **[codi]** Les columnes exactes de `list_request_events` no s'han llegit. **[inferit]** Probablement hi ha el nom del compte analitzat; no verificat.
- Google Analytics (`measurement id` i clau al codi) i Sentry amb dades d'errors. Coincideix amb [proveïdor].

### 3.9 «X segueix Y»?
No. `getViewerFollows` crida `friendships/show/{id}` i només llegeix `following`, és a dir, si el visitant segueix aquest compte. L'«Analyze» es fa localment entre dues instantànies. **[codi]**

## 4. Comparació amb les afirmacions dels proveïdors

| Afirmació | Veredicte |
|---|---|
| Gramlens: 500 registres gratuïts | **Confirmat al codi** (`maxUsers`, `:3:29514`). |
| Gramlens: ~8.000-8.500 per execució | **Parcialment confirmat**: coincideix amb 350 peticions/dia × ~25/pàgina (inferit). El codi no mostra un topall dur d'usuaris; mostra un pressupost de peticions propi, ajustable remotament i rebaixat a partir de bloquejos. |
| Gramlens: comptes verificats grans, llista truncada | **Confirmat**: senyal `should_limit_list_of_followers` i etiqueta `limited`. |
| Gramlens: llistes d'altres comptes poden sortir incompletes | **Confirmat**: hi ha tota la maquinària de detecció (`short`, `limited`, `stale`, passades extra). |
| Gramlens: només llegeix dades públiques amb la sessió de l'usuari | **Coincideix**: usa `credentials:"include"`. Això és la sessió personal de l'usuari. |
| Gramlens: llistes locals, només comptadors al servidor | **Majoritàriament confirmat** (secció 3.8); `parsing_results` i `instagram_profiles` indiquen que alguns camins antics pugen noms d'usuari. |
| Intersector: «no data is transmitted» | **Compatible** amb el que he llegit, sense cerca exhaustiva a `popup.js`. |
| Intersector: sense avís de completesa | **Confirmat**, i pitjor: desa llistes parcials sense marcar-les al camí d'interseccions (2.4). |

## 5. Les tres preguntes per a la fase següent

**(1) Quants seguidors pot recórrer un compte normal d'un tercer, i quin és el mecanisme que ho limita?**
- Ordre de magnitud que ofereix el codi: unes 8.000-9.000 per compte i dia. Mecanisme: un pressupost de ~350 peticions/24 h que l'extensió s'imposa, rebaixat per compte quan Instagram ha bloquejat. **[codi + inferit]**
- No hi ha al codi cap prova d'un topall dur del servidor, però dos senyals el fan plausible: `should_limit_list_of_followers` (talla per a comptes verificats grans) i la marca d'una llista que acaba abans del 90 % del total (`short`). També el fet que calgui «re-llegir» fins a 4 vegades per cobrir un total. **[codi]** El valor real d'avui no es pot dir sense mesurar-ho, i mesurar-ho exigiria una sessió d'Instagram, que queda fora de les nostres regles.
- Per a una sala de 43.000 seguidors: amb un compte i aquest ritme, calen uns 5 dies d'acumulació (43.000 / ~8.500) **[inferit]**, i res garanteix que arribi al total si està limitada. Per a l'artista de 799.000, impracticable.

**(2) Ordre de la llista**
- Cap text ni lògica del codi defineix l'ordre; els clients el traspassen tal qual. `rank_token` aleatori per llista suggereix que el servidor pot variar la classificació segons el testimoni, i que dues lectures donen conjunts distints. **[codi + inferit]**
- Conseqüència: **un prefix visible (les primeres pàgines) no es pot tractar com a mostra aleatòria ni representativa** sense provar-ho. Cal una prova empírica de l'ordre (per exemple, si els primers resultats tendeixen a ser comptes amb més activitat o que segueixen més gent). Aquest és exactament el biaix que calia testar i el codi no ho resol.

**(3) «Segueix X l'usuari Y?» o cerca dins la llista**
- No existeix a cap de les dues. Gramlens només pregunta si el visitant segueix un compte (`friendships/show`). **[codi]**
- Camí alternatiu **[inferit]**: l'endpoint `followers` accepta paràmetres de cerca al client web d'Instagram (`query` a «follow_list_page»). El codi llegit **no l'utilitza** per a llistes, només envia `search_surface=follow_list_page`. Que existeixi cerca dins la llista, i si els falsos negatius són els que descriu HikerAPI, s'ha de provar fora d'aquesta anàlisi.

## 6. Limitacions d'aquesta anàlisi
- Només lectura estàtica. No es pot saber què retorna avui realment Instagram ni amb quina mida de pàgina.
- La configuració remota de Gramlens pot canviar pressupost, ritme, hashes i doc_ids sense actualitzar el codi.
- `sidepanel.js` (1,4 MB) i els chunks s'han mirat només per a enviaments a servidors i missatges d'UI; no s'ha llegit línia a línia.
- Intersector: s'ha llegit `content.js` i `background.js` sencers; `popup.js` només amb cerques.
- Els números de línia de Gramlens apunten a línies minificades; la columna és orientativa (±).
