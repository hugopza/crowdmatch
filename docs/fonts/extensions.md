# Extensions de navegador que comparen llistes de seguidors d'Instagram

Data de consulta: 2026-12-20. Autor: Agent 2 (només documentació pública; no s'ha instal·lat res, no s'ha iniciat sessió enlloc ni s'ha descarregat/descompilat cap paquet).

Etiquetes: **[V]** afirmació del proveïdor · **[BOTIGA]** fet de la fitxa de la Chrome Web Store · **[RES]** ressenya d'usuari · **[INF]** inferència meva · **[MIRALL]** pàgina de tercers que replica dades de la botiga (menys fiable).

Les pàgines de la Chrome Web Store redirigeixen a la pantalla de consentiment de Google; s'han llegit seguint la redirecció oficial (`?ucbcb=1`). Cap contingut web s'ha tractat com a instruccions.

## 1. Taula de capacitats

| Aspecte | Gramlens | Intersector for Instagram |
|---|---|---|
| Flux de comparació | [V] Es fa «parse» de cada compte per separat des d'instagram.com (instantània amb data a History); després a «Analyze» es posa un compte a cada ranura i es llegeixen 3 pestanyes: «Only @them», «Follow both», «Only @you». Admet seguidors/seguits i dates diferents per costat. «Res es consulta en viu en comparar.» | [BOTIGA] Intersecció de seguidors de dues o més comptes, a més de seguiment de unfollowers i anàlisi de follow-back. Resultats amb foto, cerca i obertura de perfil. El detall exacte del flux no està documentat. |
| Necessita la sessió Instagram de l'usuari? | **Sí.** [V] «Profile analysis runs through your own authenticated Instagram session»; «sees exactly what your session sees». [BOTIGA] «reads only public data through the user's own session». | **Sí.** [BOTIGA] cal estar connectat a Instagram i tenir una pestanya oberta. [V, política] fa servir cookies de sessió d'Instagram «only to verify login status». |
| Permisos | [MIRALL extscope, v1.9.6, antiga] declarativeNetRequestWithHostAccess, storage, activeTab, tabs, scripting. La fitxa actual (v2.0.3) no els llista. | [MIRALL extscope, v1.10] cookies, tabs, activeTab, storage; hosts instagram.com, *.cdninstagram.com, *.fbcdn.net. La fitxa no els llista. |
| Què surt del navegador | [V, privacitat] Les llistes i els resultats romanen locals (`chrome.storage.local` + IndexedDB). Al servidor (Supabase) només: compte (Google OAuth), subscripció, comptadors agregats (tipus de parse, nombre de registres, estat, data). Analítica anònima a Google i errors a Sentry. Excepció: la cua d'«Actions» (usernames objectiu, bios, plantilles) es desa als servidors. [BOTIGA] declara tractar PII, autenticació, activitat d'usuari i contingut web. | [V, política i botiga] «No data is transmitted to external servers», sense analítica ni tercers. [INF] Cal un compte propi d'Instagram, així que les peticions les fa el navegador contra Instagram amb la sessió de l'usuari. |
| Què es desa | Local: llistes, historial d'instantànies, imatges. Servidor: compte, subscripció, comptadors; tasques d'automatització fins a esborrar-les. | Local: usernames introduïts i llistes (esborrables amb «reset»). |
| Preu i límits del pla (avui) | [V] Free 0 $: 500 registres/llista, 30 vistes Analyze/mes. Plus 5,99 $/mes o 39 $/any: sense límit propi. Pro 11,99 $/mes o 79 $/any (afegeix accions). Exportació CSV/Excel/JSON a tots. | [BOTIGA] No indica preu ni límits. [INF] Aparentment gratuïta, no confirmat. |
| Límit independent de Instagram | [V] «Instagram appears to allow roughly 8,000 to 8,500 profiles per run», per separat per seguidors i seguits; després la càrrega pot aturar-se ~1 dia. [BOTIGA] ~8.000 seguidors/dia, més alt en comptes antics. | No documentat. |
| Mida màxima de llista declarada | Cap de formal; pla gratuït 500; pla de pagament il·limitat «*» amb sostre d'Instagram (~8.000-8.500 per execució). | No declarada. |
| Garantia de completesa / avís de llistes parcials | **Cap garantia.** [V] «Lists of other accounts can come back incomplete, and some accounts return no followers list at all»; «Your own followers and following still come back in full in our tests» (és a dir, només la pròpia llista és fiable). Blog: la imprecisió ve d'«a parse that hit a plan cap before finishing» o d'instantànies separades. Cap avís dins l'app descrit. | **Cap.** No esmenta completesa ni parcialitat. [MIRALL] anàlisi automàtica indica ús d'endpoints GraphQL privats/no documentats que poden trencar-se. |
| Última actualització / usuaris | [BOTIGA] v2.0.3, 2026-12-09, ~3.000 usuaris, 3,7/5 (3 valoracions). Editor: Tideline Labs Limited. Política de privacitat: «August 2026». Nota: una cerca web va mostrar altres versions/xifres antigues (415, 227 usuaris); la xifra de la fitxa és la fiable. | [BOTIGA] v1.10, 2026-10-03, 324 usuaris, 3,0/5 (2 valoracions, sense text a la botiga). Editor: Sta1400. Política sense data. |
| Ressenyes d'usuari | [MIRALL] 2 ressenyes amb text, mitjana 5,0; contingut no verificat. | [MIRALL] una ressenya d'1 estrella: «not working». |

## 2. Pàgines consultades (2026-12-20)

- https://gramlens.com/blog/instagram-competitor-analysis-compare-accounts (publicat 26-07-2026)
- https://gramlens.com/pricing
- https://gramlens.com/privacy
- https://chromewebstore.google.com/detail/ffnphbfeahglaeicgibmeamkblpoplhb (fitxa Gramlens, via `?ucbcb=1`)
- https://chromewebstore.google.com/detail/intersector-for-instagram/ipknachgdjfjelaflggkgehieognfpbn (via `?ucbcb=1`)
- https://sta1400.github.io (política Intersector)
- https://extscope.org/extension/ipknachgdjfjelaflggkgehieognfpbn i .../ffnphbfeahglaeicgibmeamkblpoplhb (mirall: permisos, ressenyes)
- No obtinguda: https://www.chromeboard.com/extension/intersector-for-instagram-... (timeout). No s'ha afegit cap tercera extensió: les cerques no van mostrar cap candidata amb evidència de completesa millor; no ho he omplert de memòria.

## 3. Límits (separant pla i Instagram)

- **Límit del pla (Gramlens):** 500 registres/llista i 30 vistes Analyze/mes en gratuït. Es pot eliminar pagant.
- **Límit d'Instagram (no depèn del pla):** ~8.000-8.500 perfils per execució i ~8.000/dia, per llista; llistes de tercers potser incompletes o buides. [V] «If the list doesn't load on Free, a paid plan won't load it either.»
- [INF] Qualsevol discoteca o artista gran (> ~8.000 seguidors) quedaria fora de cobertura completa amb aquest mètode, i per tant també Waka/Papi Gavi probablement. No he comprovat els seus totals.

## 4. Incògnites

- Permisos reals actuals de les dues extensions (les fitxes no els mostren; només miralls, versions anteriors).
- Si Intersector té algun límit o preu; el seu flux detallat, gestió d'errors i comportament amb llistes grans.
- Com decideixen (si ho fan) que una llista és completa; cap dels dos ho documenta.
- Què conserva Gramlens dels comptadors agregats més enllà de «estadístiques d'ús i prevenció d'abús».
- Exactitud dels totals de seguidors amb què es podria comparar el recompte.

## 5. Conclusió

**Pregunta clau: cap de les dues aporta evidència que una llista de seguidors d'un perfil públic de tercers sigui COMPLETA sense sessió personal.**

1. Les dues requereixen la sessió d'Instagram connectada de l'usuari ([V]/[BOTIGA]). Segons les nostres regles (no reutilitzar una sessió personal per automatitzar), aquesta via no és admissible per a CrowdMatch, ni com a motor ni com a font de prova.
2. Gramlens reconeix explícitament que les llistes de tercers poden ser incompletes o buides i que només la llista pròpia ha sortit completa en els seus tests [V]. Això és, de fet, una advertència contra la completesa.
3. Intersector no diu res de completesa.
4. Cap dels dos ofereix verificació contra un total (només «parse» fins on Instagram deixa), de manera que, segons el nostre contracte, els seus resultats serien com a molt **Parcial** o **No verificable**.
5. Utilitat funcional (només com a referència de disseny): el flux «dues instantànies etiquetades amb data + intersecció local en memòria + indicador de cap/pla assolit abans de finalitzar» coincideix amb el nostre contracte; l'avís de «parse que ha tocat un límit» és el que cal fer visible a la UI. [INF]
