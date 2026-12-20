# Auditoria d'InstagramMutualFollowerChecker

Auditoria **només de lectura** (res instal·lat ni executat). El contingut del repositori s'ha tractat com a dades no fiables. Les afirmacions marcades **[Codi]** surten de la lectura directa; les marcades **[Inferència]** són deduccions no executades.

## 1. Identificació

- Repo: <https://github.com/OscarFromNZ/InstagramMutualFollowerChecker>
- Commit auditat (HEAD): `69c343d9574545487338cccb3f1a706d9832d0c5` (2026-05-25, "Update README.md"). [Codi]
- Activitat: 12 commits, un sol autor. Primer commit 2025-02-09. L'últim canvi de codi és `51c9076` (2026-05-25); els tres últims commits només toquen el README. Sense proves (`package.json` té `"test": "echo \"Error: no test specified\" && exit 1"`). [Codi]
- Llenguatge: JavaScript (Node/Express, CommonJS, plantilla EJS). Unes 730 línies en total; el motor són 181 línies. [Codi]
- Pàgina de permalinks: `https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/<fitxer>#L<línia>`

## 2. Llicència

- **No hi ha cap fitxer LICENSE/COPYING** (`git ls-files` no en llista cap). Només hi ha la declaració `"license": "ISC"` a [package.json:11](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/package.json#L11) i «ISC» al final del [README.md](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/README.md). [Codi]
- Sense text de llicència no hi ha nom de titular ni l'avís de copyright que la ISC exigeix conservar a les còpies. [Inferència jurídica, no és assessorament legal] La intenció de la declaració és clara i probablement suficient per a una reutilització de bona fe amb atribució, però és més feble que un LICENSE real.
- Conseqüència: copiar codi és arriscat i, a més, no n'hi ha gaire que valgui la pena copiar (vegeu la secció 8). Recomanació: **no copiar codi**; reescriure i, com a molt, citar el repo com a referència funcional.

## 3. Dependències

`package.json` declara: dotenv ^16.4.7, ejs ^3.1.10, express ^4.21.2, express-session ^1.18.1, insta-api ^1.0.8, node-fetch ^2.7.0. [Codi, package.json:13-18]

- **`insta-api` no s'usa enlloc del codi** (cap `require`; només al README). Arrossega `got@8.3.2`, `node-fetch@1.7.3`, `cheerio`, `colors`, etc. [Codi, package-lock.json:992-1003]
- Les versions de `package.json` són rangs (`^`); les conclusions de sota s'apliquen a les versions **fixades al `package-lock.json`** (172 paquets). Amb `npm install` sense lock, el resultat podria diferir.
- Consulta OSV (API `querybatch`, 2026-12-20) sobre les versions del lock. [Mesura, executada per consulta d'API, no s'ha executat codi del repo]: avisos a body-parser 1.20.3, qs 6.13.0, path-to-regexp 0.1.12, on-headers 1.0.2 (via express-session), proxy-addr 2.0.7, brace-expansion, minimatch, css-what 6.2.2, decode-uri-component 0.2.2, got 8.3.2, http-cache-semantics 3.8.1, node-fetch 1.7.3, undici 7.25.0 (molts avisos). `express`, `ejs`, `express-session`, `dotenv` i `node-fetch 2.7.0` no apareixen directament. No s'ha avaluat l'explotabilitat de cada avís; molts són DoS/ReDoS rellevants només si el servidor és accessible.
- Valoració: el conjunt és antic i amb deute; cal tractar-lo com a no reutilitzable com a base de dependències.

## 4. Com funciona i credencial

[Codi] Servidor Express. `POST /api/mutual-followers` (apiRoutes.js:27) rep `usernames[]`, i `GET /api/profile/:username` (apiRoutes.js:54). El servei crida:

1. `GET https://i.instagram.com/api/v1/users/web_profile_info/?username=…` ([instagramService.js:50](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L50))
2. `GET https://i.instagram.com/api/v1/friendships/{id}/followers/?count=50&max_id=…` ([L78](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L78))

Són endpoints **de l'API privada mòbil** de la plataforma, no l'API oficial. Es camufla com a app Android amb `User-Agent: Instagram 76.0.0.15…` i `X-IG-App-ID` fix ([L13-19](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L13-L19)). Això és suplantar un client i xoca amb els nostres requisits 5 (sense cookies ni sessions, sense eludir controls).

**Credencial:** cookie `sessionid` d'una sessió personal llegida de `INSTAGRAM_SESSION_ID` a `.env` i enviada com a capçalera `Cookie` ([L9-19](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L9-L19)). `.env` és a `.gitignore`; `.env.example` conté un valor de farciment. No s'ha trobat cap credencial real al repo. El README ([instruccions d'instal·lació](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/README.md)) indica a l'usuari que copiï la cookie del navegador.

**Possibles fuites** [Inferència a partir del codi]: (a) `console.error('…', error)` imprimeix l'objecte d'error sencer ([apiRoutes.js:49](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/routes/apiRoutes.js#L49)); no es veu que `node-fetch` 2 hi posi les capçaleres, però no s'ha executat. (b) El servidor no té autenticació ni límit de peticions: qui hi arribi pot gastar la sessió de l'amfitrió (proxy obert). (c) Les respostes no inclouen la cookie. (d) Els missatges d'error de sessió expliquen el nom de la variable, no el valor.

## 5. Completesa, errors, truncament, duplicats, intersecció

- **Cap criteri de completesa.** Es considera acabada la llista quan `next_max_id` és buit o la pàgina és buida ([L104](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L104)). No es compara mai amb el total públic ni es marca l'estat. [Codi]
- **Truncament silenciós per límit:** `limit = 10000` per defecte i el bucle surt amb `followers.length < limit` ([L25, L68, L73](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L73)); `getMutualFollowers` no passa cap límit ([L151](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L151)) i la resposta no indica el truncament. [Codi]
- **Truncament silenciós per error:** una resposta no OK (inclosos 429 i 5xx) fa `break` i es retorna la llista parcial com si fos completa ([L84-87](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L84-L87)); qualsevol excepció a la paginació fa el mateix ([L109-113](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L109-L113)). Només el 401 llança error. El 429 queda per tant com a resultat «correcte» però parcial; el codi que busca «Rate limit/429» a apiRoutes.js:17 és inabastable per a aquest camí. [Codi]
- **Falsos positius de classificació d'errors:** es detecten per `msg.includes('session')` (apiRoutes.js:8, instagramService.js:60,110), fràgil. [Codi]
- **Comptes sense `username` descartats** en silenci ([L93](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L93)).
- **Sense deduplicació** ni detecció de pàgines repetides o de bucle de cursor. [Codi]
- **Coincidència per `username`**, no per id ([L165-169](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L165-L169)); és sensible a canvis de nom i a majúscules. El `pk` es desa però no s'usa per comparar. Contradiu el nostre requisit d'identificador estable.
- **Intersecció:** construeix un `Set` per llista i filtra la primera: O(|A|+|B|) en temps, correcte per a mides grans; però el resultat retorna l'array de la primera llista filtrat, de manera que duplicats a A s'inflen. [Codi]
- **Causa real de la lentitud per sobre de ~10.000:** no és la intersecció (és lineal i trivial). És la **recollida seqüencial**: 50 comptes per pàgina i `await delay(1500)` després de cada pàgina ([L75, L108](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L108)). [Càlcul/Inferència, no executat]: 10.000 seguidors = 200 pàgines, ≥300 s només en espera (+ latència); 1.000.000 = 20.000 pàgines, ≈8,3 h per llista, sense cap reintent ni represa. Les dues llistes s'obtenen en paral·lel (`Promise.all`, L150), cosa que només redueix el temps a la meitat. A més, l'objecte per seguidor guarda `full_name` i `profile_pic_url`, que no cal i multiplica la memòria.
- **Caché sense caducitat ni límit:** `this.cache` guarda les llistes completes de seguidors indefinidament en memòria del procés ([L7, L26-29, L41](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L41)). Això viola «descarta els identificadors quan acabi» i serveix dades obsoletes; també cacheja llistes parcials. [Codi]

## 6. Persistència i logs

- Disc: **cap escriptura de fitxers de dades** al codi [Codi, lectura completa dels 4 fitxers JS]. Cap base de dades (`app.database` queda `undefined`).
- Memòria: la caché anterior. `express-session` amb el magatzem per defecte (memòria) i `saveUninitialized:false` ([Website.js:101-106](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/Website.js#L101-L106)); no s'utilitza cap dada de sessió.
- Logs: `console.warn` amb el nom d'usuari objectiu ([L85, L111](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/services/instagramService.js#L85)) i `console.error` amb l'error complet. No es registren identificadors de seguidors. Seria inacceptable per a nosaltres l'ús d'identificadors d'objectiu als logs (req. 4).
- Resposta: retorna **tots els seguidors comuns amb username, id, nom i foto** ([apiRoutes.js:42-47](https://github.com/OscarFromNZ/InstagramMutualFollowerChecker/blob/69c343d9574545487338cccb3f1a706d9832d0c5/routes/apiRoutes.js#L42-L47)); el nostre contracte prohibeix mostrar noms de coincidències.

## 7. Taula de troballes

| # | Troballa | Fitxer:línia | Gravetat |
|---|---|---|---|
| 1 | Usa la cookie `sessionid` d'una sessió personal; prohibit pel nostre req. 5 | services/instagramService.js:9-19 | Crítica (bloquejant) |
| 2 | Endpoints privats mòbils amb UA/App-ID suplantats | services/instagramService.js:6,13-17,50,78 | Alta |
| 3 | Error HTTP/excepció durant la paginació retorna llista parcial sense avís (inclòs 429) | services/instagramService.js:84-87,109-113 | Alta |
| 4 | Truncament silenciós a 10.000 | services/instagramService.js:25,68,73,151 | Alta |
| 5 | Cap criteri/estat de completesa ni comparació amb el total públic | services/instagramService.js:104 | Alta |
| 6 | Coincidència per username, no per id estable | services/instagramService.js:164-169 | Alta |
| 7 | Sense deduplicació ni detecció de bucle de cursor | services/instagramService.js:92-101,104 | Mitjana |
| 8 | Espera fixa d'1,5 s per cada 50 seguidors: cota dura de rendiment | services/instagramService.js:75,108 | Mitjana |
| 9 | Caché en memòria sense caducitat amb totes les llistes | services/instagramService.js:7,26-29,41 | Mitjana |
| 10 | Resposta i UI exposen noms de les coincidències | routes/apiRoutes.js:42-47; views/index.ejs:208-215 | Mitjana |
| 11 | XSS: `full_name`, `username` i `profile_pic_url` d'un tercer s'insereixen amb `innerHTML` sense escapar (un seguidor pot posar HTML al seu nom) [Inferència, no executat] | views/index.ejs:208-215 | Mitjana |
| 12 | Logs amb nom d'usuari i error complet | services/instagramService.js:85,111; routes/apiRoutes.js:49,65 | Mitjana |
| 13 | Sense autenticació ni límit de peticions al servidor; ús de la sessió de l'amfitrió | Website.js:95-110 | Mitjana |
| 14 | Dependència `insta-api` no usada, arrossega paquets amb avisos | package.json:17; package-lock.json:992 | Baixa |
| 15 | Avisos OSV en transitives (body-parser, qs, path-to-regexp, got, undici, etc.) | package-lock.json | Baixa/Mitjana |
| 16 | Sense LICENSE, només declaració ISC | package.json:11; README | Mitjana (legal) |
| 17 | Sense tests, classificació d'errors per subcadena | package.json:8; routes/apiRoutes.js:8-23 | Baixa |
| 18 | `express.urlencoded()` sense `extended` (obsolet) | Website.js:97 | Baixa |

## 8. Recomanació per parts

| Part | Decisió | Motiu |
|---|---|---|
| `services/instagramService.js` (obtenció) | **Reescriure** (no reutilitzar) | Depèn de la cookie i d'endpoints privats suplantats; no té estat de completesa; falla en silenci. |
| `findIntersection` | **Reescriure** | 5 línies; ha de treballar amb ids estables, `Set` únic i comptar sense duplicar. |
| Paginació/reintents | **Reescriure** | Cal detectar cursor repetit, pàgina repetida, quota i cancel·lació; i marcar Parcial/No verificable. |
| Rutes Express / `Website.js` / `index.ejs` | **No reutilitzar** | Servidor, sessions i UI innecessaris; XSS; exposa coincidències. |
| Caché | **Eliminar** | Contradiu «processa en memòria i descarta». |
| Dependències | **No heretar cap** | Avisos i `insta-api` mort. El nostre motor ha de ser TypeScript sense dependències d'execució. |
| Llicència | **Només referència funcional** | Evita la incertesa sobre ISC sense fitxer de llicència. |

**Conclusió:** el valor de reutilització és pràcticament nul. Aprofitem només la lliçó funcional: la lentitud ve de la paginació de 50 amb espera fixa, no del càlcul, i els errors silenciosos són la principal font de falsos «complets».

## Revisió de Codex

Revisió independent de Codex (`gpt-6.3-astra`) en tres passades, sense accés als informes dels subagents fins a la revisió final.

1. **Contracte, abans del codi.** Tres falsos «verificats» possibles: pàgines antigues d'una memòria cau, revisions
   reutilitzades (ABA) i un nom d'usuari que canvia de titular. També va detectar ambigüitats: la precedència entre
   estats, els parcials entre captures i el tancament per parella. Tot es va incorporar a [contracte.md](contracte.md).
2. **Proves adverses** (`gpt-6.2-sol`). 3.000 escenaris amb llavor fixa i un oracle ingenu. Va trobar un defecte de
   cancel·lació: una font que respon a l'instant bloquejava el temporitzador d'avortament. Es va corregir.
3. **Revisió final, abans de publicar.** Tres P0 que els 108 tests existents no detectaven: revisions de la sala
   reutilitzades entre parelles, garanties de la font que canviaven a mitja consulta, i un getter que filtrava el missatge
   d'error. També cinc P1 i cinc P2. Codex en va corregir els de codi, amb proves de regressió, i l'orquestrador els de
   documentació i CI: accions fixades per SHA, `persist-credentials: false` i l'enllaç a l'informe privat retirat.

Coincideix amb aquesta auditoria a no reutilitzar res del repositori analitzat.
