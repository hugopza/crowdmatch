# Fase 2 · Vies alternatives per aproximar la tirada d'un artista entre els seguidors d'una sala

Data: 2026-12-20. Cost: 0 €. Cap compte creat, cap sessió usada, cap llista descarregada, cap identitat registrada.
Abast: només anàlisi de vies. La simulació estadística la fa Codex; aquí només hi ha la precisió necessària per jutjar.

Etiquetes: **[DOC]** documentació primària llegida avui · **[VENEDOR]** afirmació comercial o de blog · **[USUARIS]** informes d'usuaris · **[MESURAT]** comprovat avui per mi · **[INFERIT]** deducció meva · **[NO ACCESSIBLE]** pàgina que no s'ha pogut llegir · **[NO VERIFICAT]** coneixement general que avui no he pogut contrastar amb cap font.

## 1. Veredicte

**El projecte no queda descartat, però només sobreviu una via que mesuri seguiments reals sense dependre dels propietaris, i és manual.** Avui no puc afirmar que funcioni: depèn de tres incògnites que només es poden resoldre des d'un compte amb sessió, cosa que jo no puc fer. L'usuari les pot resoldre en uns 30 minuts (secció 8).

Classificació, de més a menys útil per decidir:

| # | Via | Què mesura | Estat |
|---|---|---|---|
| 1 | **Mostreig manual de membres** (una persona obre perfils de seguidors de la sala i mira si segueixen cada artista) | Seguiments reals, per compte, sobre una mostra | **Candidata. Pendent de 3 proves** |
| 2 | **Senyals amb cooperació** (enquesta a les històries de la sala; captura d'Insights de l'artista) | Preferència declarada o seguidors reals per ciutat | Viable, però trenca la condició 1 del producte |
| 3 | **Estimacions publicitàries de Meta** (zona × interès) | Senyal modelitzat, per rang | Gratuït i conforme; precisió baixa; cal provar si l'interès existeix |
| 4 | **Comptador «Seguit per…» des del compte actual del promotor**, sense seguir ningú nou | Seguiments reals dins la xarxa pròpia del promotor | Cribratge ràpid, mostra de conveniència |
| 5 | **Senyals fora d'Instagram** (Spotify, YouTube, Bandsintown, Songkick, TikTok) | Popularitat general, no de la sala | Feble; **falla per a Papi Gavi** |
| ✗ | **Seguir en massa una mostra per fer servir «seguidors en comú» com a aparell de mesura** | Seria \|S ∩ B\| exacte | **Rebutjada** (secció 3) |

Tres conclusions que condicionen la resta:

1. **Cap via gratuïta i conforme dona un nombre defensable de la intersecció.** El que és assolible és un **rànquing d'artistes amb marge d'error**, i només si la mostra de la via 1 resulta ser raonablement aleatòria. Una mostra gran però treta del capdamunt de la llista no val.
2. **Els senyals de fora d'Instagram no cobreixen aquest tipus de talent.** Papi Gavi és sobretot un creador de YouTube i Twitch; Songkick no el té i no li he trobat pàgina a Spotify [MESURAT]. Per a artistes-influencer, Instagram és l'única font amb senyal.
3. **Gairebé tota la documentació d'Instagram i del centre d'ajuda de Meta per a empreses és il·legible sense sessió** [NO ACCESSIBLE]. Tot el que afecta el comportament de l'app (ordre de les llistes, exactitud de comptadors, límits) queda com a incògnita fins que l'usuari faci les proves.

## 2. Comprovació de pertinença feta a mà (via 1)

### 2.1 Mecanisme

Una persona, des del seu compte normal i sense cap eina:

1. Obre la llista de seguidors de la sala i tria membres segons una regla fixada abans de mirar (secció 2.3).
2. Per a cada membre **públic**, obre la seva llista de **seguits** i hi cerca cada artista candidat. Una sola obertura serveix per a tots els artistes.
3. Per a cada membre **privat**, la llista de seguits no és visible. Alternativa: cercar el nom del membre dins dels **seguidors de l'artista**, on també surten els comptes privats.
4. Apunta només palets: «comprovats», «segueix l'artista 1», «segueix l'artista 2»… Cap nom.

### 2.2 Què se sap i què no

| Qüestió | Resposta d'avui | Tipus |
|---|---|---|
| La cerca dins dels **seguidors** d'un compte gran dona falsos negatius? | Sí: «Instagram can return nothing for such a username even when that account is a follower» (HikerAPI, fase 1). En verificats, «the name filter is ignored» (GetSocialAPI, fase 1) | [DOC] i [VENEDOR], sobre l'API interna; **no mesurat a l'app** |
| La cerca dins dels **seguits** d'un membre és fiable? | Desconegut. Una llista de seguits és petita (límit històric de 7.500), i per això és el sentit més prometedor | [INFERIT]. **Incògnita crítica 2** |
| Què es veu d'un membre privat? | Guies de tercers: només els seguidors en comú amb qui mira. Les seves llistes no | [VENEDOR]; ajuda oficial [NO ACCESSIBLE] |
| «Seguit per A, B i N més»: N és exacte? | Cap font primària. Les guies descriuen el format i que en tocar-lo s'obre una pestanya de comuns, res més | [VENEDOR]. **Incògnita** (prova T1) |
| La llista de seguidors d'un tercer es veu sencera? | Gramlens (fase 1): les llistes d'altri acaben per sota del comptador i s'aturen cap a 8.000–9.000 | [VENEDOR], sobre l'API web; **no mesurat a l'app** |
| En quin ordre surt la llista de seguidors d'un tercer? | **Cap font trobada** | **Incògnita crítica 1** |

### 2.3 El problema real: el marc de mostreig

El risc no és la mida de la mostra, és d'on surt. Si l'app ensenya primer els comptes que l'observador ja coneix, o els més recents, o talla la llista en uns milers, els primers 300 membres **no representen** els 43K. Biaixos previsibles [INFERIT]:

- **Ordre de la llista**: si és per antiguitat o per proximitat a l'observador, la mostra sobrerepresenta un tipus de seguidor.
- **Membres privats**: si només es comproven els públics, la mostra exclou una part gran i sistemàticament diferent (previsiblement, el públic jove local). Cal comprovar-los pel sentit invers o declarar-los «desconeguts» i donar el resultat amb franges.
- **Falsos negatius de la cerca**: sempre empenyen el resultat a la baixa, i més en artistes grans o verificats. Això pot **invertir el rànquing** entre un artista gran i un de petit.
- **Comptes inactius o falsos** entre els seguidors de la sala: rebaixen totes les proporcions per igual; no alteren el rànquing.

Una regla de selecció defensable seria, per exemple, cercar dins la llista de la sala una sèrie de combinacions de lletres decidides per sorteig i agafar el primer resultat de cadascuna. Només val si la cerca dins la llista de la sala funciona amb 43K (prova T3). **Sense una regla així, la via 1 dona una xifra, però no una estimació.**

### 2.4 Precisió, temps i cost

Marge d'error al 95% d'una proporció, amb mostra aleatòria simple [càlcul estàndard]:

| Mostra | Si un 3% segueix l'artista | Si un 10% | Si un 20% |
|---|---|---|---|
| 100 | ±3,3 punts | ±5,9 | ±7,8 |
| 200 | ±2,4 | ±4,2 | ±5,5 |
| 400 | ±1,7 | ±2,9 | ±3,9 |

Com que tots els artistes es comproven sobre **els mateixos membres**, la comparació és aparellada. Amb 200 membres es distingeixen diferències d'uns 5–6 punts; amb 400, d'uns 4. Artistes amb diferències més petites queden en empat tècnic. Això és el sostre; els biaixos de 2.3 no es redueixen amb més mostra.

- **Temps** [INFERIT, cal cronometrar]: uns 20 s per obrir un membre i uns 8 s per artista cercat. Amb 5 artistes, més o menys 1 minut per membre: **unes 3 h 20 min per a 200 membres, unes 6 h 40 min per a 400**. Afegir un artista costa uns 27 minuts per cada 200 membres.
- **Cost**: 0 €. Temps d'una persona.
- **Límits**: desconeguts. Si Instagram mostra un avís o bloqueja accions, s'ha d'aturar; continuar seria eludir una quota.

### 2.5 Permisos

- Mirar perfils i llistes a mà és l'ús normal de l'app. La clàusula llegida a la fase 1 prohibeix accedir o recollir informació «in an automated way without our express permission» [DOC, via arxiu]. No he trobat cap text que prohibeixi el recompte manual d'agregats [INFERIT; no és assessorament legal].
- **Que ho faci un agent d'IA controlant el navegador seria automatització** i queda exclòs. La via només és admissible si la fa una persona.
- Privadesa: la persona veu identitats en pantalla, però només s'apunten palets. Compatible amb «cap identitat registrada» sempre que no es facin captures ni llistes.

## 3. «Seguidors en comú» com a aparell de mesura: rebutjada

**La idea.** Un compte observador segueix una mostra S de seguidors de la sala. A cada perfil d'artista, «Seguit per A, B i N més» donaria quants dels comptes que segueix també segueixen l'artista: \|S ∩ B\| calculat per Instagram, sense falsos negatius de cerca i en un minut per artista. Tècnicament és enginyosa. És una mala idea per sis motius, i qualsevol dels tres primers ja n'hi ha prou:

1. **Enregistra identitats.** La llista de seguits del compte observador és, literalment, la llista de la mostra desada a Instagram, i visible per a tercers si el compte és públic. Incompleix «cap identitat de seguidor registrada».
2. **Notifica cada persona.** Cada seguiment genera un avís al membre, i els privats reben una sol·licitud. Són centenars de desconeguts contactats per fer-ne una mesura que no han demanat. Qui ho fa és el compte personal del promotor, perquè no podem crear comptes.
3. **Xoca amb la política de correu brossa.** Meta prohibeix interactuar o crear actius «either manually or automatically, at very high frequencies», i pot restringir freqüències més baixes si hi ha «signals of inauthenticity» [DOC, normes de la comunitat via Open Terms Archive]. Seguir centenars de desconeguts amb una finalitat que no és seguir-los hi encaixa. Risc: bloqueig d'accions o del compte personal del promotor.
4. **Els límits la fan lenta i petita.** Màxim de seguits: 7.500 segons totes les fonts secundàries; el text oficial és [NO ACCESSIBLE]. L'abril de 2026 uns usuaris van dir que es podia superar, sense confirmació d'Instagram [USUARIS]. Ritme: «about 150 per day» i «around 10 per hour» segons Metricool, que no cita cap font oficial [VENEDOR]. Una mostra de 400 serien uns 3 dies; i els seguits previs del promotor contaminarien S.
5. **Els privats esbiaixen la mostra.** Un membre privat no compta fins que accepta. Acceptar un desconegut no és aleatori: S acabaria sent «públics més els privats que accepten qualsevol».
6. **No sabem si N és exacte.** Cap font primària diu si el comptador és exacte, arrodonit o truncat. Tot el valor de l'aparell depèn d'això.

A més, desfer-ho (deixar de seguir tothom) és una segona onada d'accions en massa. **No s'ha de provar, ni a escala petita.**

**El que sí que és admissible (via 4):** fer servir el mateix comptador **sense seguir ningú nou**. El promotor ja segueix gent de l'entorn local. A cada perfil d'artista, «Seguit per … i N més» diu quants dels seus seguits segueixen l'artista. Un minut per artista, 0 €, cap acció. És una mostra de conveniència (la xarxa del promotor, no els seguidors de la sala) i només serveix de cribratge, però mesura seguiments reals i permet la prova T1.

## 4. Eines publicitàries de Meta (via 3)

### 4.1 Què hi ha documentat

| Element | Què diu la font | Tipus |
|---|---|---|
| `reachestimate` (v25.0) | «returns a range-based size» amb `users_lower_bound` i `users_upper_bound`. «When unavailable, the endpoint returns -1». Cal `targeting_spec` | [DOC] |
| `delivery_estimate` (v25.0) | Demana `optimization_goal` i `targeting_spec`. La pàgina de referència llegida no descriu els camps de la resposta. Segons el registre de canvis, des de 2021 són `estimate_mau_lower_bound` i `_upper_bound`, definits com a persones actives el darrer mes que compleixen la segmentació | [DOC] parcial + resum de cercador |
| Cerca d'interessos (`/search?type=adinterest`) | Retorna `id`, `name`, `path`. «Not all available interests will be returned in a search»; es poden reanomenar | [DOC] |
| Zona | Ciutat amb radi de **17 a 80 km**. Punt lliure amb radi d'**1 a 80 km**. `location_types`: només `['home','recent']` | [DOC] |
| Què és un «interès» | La documentació de desenvolupadors no ho defineix. L'ajuda per a empreses només retorna el títol | [NO ACCESSIBLE] |
| Llindar mínim i amplada dels rangs | Cap pàgina llegida ho indica | [NO ACCESSIBLE] |
| Consolidació d'interessos 2025–2026 | Meta ha fusionat interessos, també de música, i des del 15 de gener de 2026 bloqueja els retirats. Cap llista de quins artistes queden | [VENEDOR] + registre de canvis citat pel cercador |

### 4.2 Avaluació

- **Què mesura.** Un rang de comptes que Meta **classifica** com a interessats en un tema dins d'una zona. És un senyal modelitzat, no la llista de qui segueix l'artista [NO VERIFICAT avui: la pàgina oficial que ho explicaria és inaccessible; la documentació no parla enlloc de seguiments]. Unitat: comptes del Centre de comptes segons un tercer [VENEDOR], no seguidors d'Instagram.
- **Què no mesura.** Els seguidors de la sala. La zona substitueix la sala: «gent de Sabadell» en lloc de «seguidors de Waka».
- **Existeix l'interès per a un DJ concret?** No ho he pogut comprovar: la cerca demana un testimoni d'accés d'un compte publicitari. Per a artistes locals o mitjans, el més probable és que no existeixi [INFERIT]. Si no existeix, la via no dona res per a aquell artista, i el rànquing queda incomplet.
- **Zona.** El radi mínim d'una ciutat (17 km) des de Sabadell inclou Terrassa i una part de l'àrea de Barcelona. Un punt al centre amb radi d'1 a 5 km ajusta millor.
- **Precisió.** Rangs amples sobre una població petita. Dos artistes amb tirada semblant cauran al mateix rang o sota el mínim. Serveix, com a molt, per separar ordres de magnitud.
- **Cost.** Consultar estimacions en un esborrany no gasta res [NO VERIFICAT amb font oficial avui; cal un compte publicitari existent del promotor]. Un minut per artista.
- **Condicions.** Ús oficial i previst de l'eina. Conforme.

### 4.3 Eina de superposició d'audiències

- Compara audiències **desades al propi compte publicitari**. L'ajuda oficial només retorna el títol [NO ACCESSIBLE].
- Mínim per mostrar resultat: 1.000 segons unes fonts, 10.000 segons d'altres [VENEDOR, contradictori].
- Una audiència d'interacció amb un perfil d'Instagram es crea a partir del **perfil professional propi**: `ig_business_profile_all` és «People who visited **your** Instagram business profile or engaged with…», amb retenció màxima de 730 dies. La guia **no llista cap esdeveniment de «seguidors»** [DOC].
- Conseqüència: **un promotor amb només el seu compte publicitari no pot crear una audiència amb el públic de la sala ni amb el d'un artista.** Caldria que la sala i l'artista compartissin les seves audiències, i fins i tot així serien persones que han interactuat, no seguidors, i en forma de percentatge. No és una via per al producte.

## 5. Senyals fora d'Instagram (via 5)

Proves fetes avui, una petició per pàgina [MESURAT]:

| Font | Resultat per a Papi Gavi |
|---|---|
| Spotify | **No he trobat cap pàgina d'artista.** Dues cerques sense resultat; cap pàgina llegida |
| YouTube | La pàgina del canal redirigeix a la pantalla de consentiment; **no llegida**. Un agregador de tercers dona «El canal de Gavi», uns 1,3 M de subscriptors i un videoclip «Perreo Duro – Papi Gavi x Alex Martini» [VENEDOR] |
| TikTok (`@agavilanyt`) | La pàgina només retorna el títol genèric. **Sense dades**; ni tan sols confirmo que l'identificador existeixi |
| Bandsintown | **403**. No llegit |
| Songkick | «Sorry, we found no results for "Papi Gavi"» |
| Last.fm (via cercador) | Una entrada «PAPI GAVI REACCIONA A» amb uns 98 oients; no confirmo que sigui ell |
| Twitch (via cercador) | Existeix `papigavitv` en un rastrejador de tercers |

Què dona cada font en general:

- **Spotify.** Oients mensuals i, segons usuaris del fòrum, les 5 ciutats principals a «Sobre l'artista» [USUARIS; no comprovat en cap pàgina avui]. Sabadell no sortirà gairebé mai entre les 5 d'un artista: el senyal es queda a «Barcelona» o «Madrid». Chartmetric ven fins a 50 ciutats, de pagament, i des de l'agost de 2024 són estimacions [VENEDOR].
- **YouTube Charts & Insights.** «Shows you what's popular in cities and regions around the world», sobre visualitzacions de cançons oficials, sense Shorts [DOC]. La pàgina no diu si és d'accés públic ni quins artistes hi entren. Un creador que no és sobretot músic probablement no hi surt [INFERIT].
- **Bandsintown i Songkick.** Compten seguidors globals de l'artista, no locals; i només hi són els artistes amb gires registrades.
- **TikTok.** Total de seguidors, sense geografia pública.

**Avaluació.** Mesuren persones o oients a escala de país o gran ciutat, mai els seguidors d'una sala. Biaix cap a artistes amb catàleg musical; un DJ resident o un creador de contingut amb molta tirada local surt a zero. Cost 0 €, 5 minuts per artista. Útils com a context, **no com a rànquing a escala de sala**.

## 6. Altres vies legítimes (via 2 i complements)

Totes depenen d'algú altre, i per tant trenquen la condició 1 del producte («no dependre dels propietaris»). Les incloc perquè l'objectiu comercial ha canviat a «quin artista té més tirada», i perquè el promotor ja negocia amb sales i agents.

| Via | Què mesura | Biaix | Temps i cost | Estat |
|---|---|---|---|---|
| **Enquesta a les històries de la sala** («Qui voleu veure?») | Preferència declarada de seguidors reals | Només respon qui veu les històries: la part activa, que és també la que compra entrades | 24 h, 0 € | Conforme: és una funció de l'app. Cal la sala |
| **Captura d'Insights de l'artista** (ciutats principals dels seus seguidors) | Seguidors reals per ciutat, segons Instagram | Només les ciutats principals; Sabadell quedarà dins «Barcelona». Depèn que l'agent l'enviï | Minuts, 0 € | [NO VERIFICAT avui]: no he pogut llegir l'ajuda d'Insights. Pràctica habitual en contractació |
| **Exportació oficial de seguidors de la sala** | Llista completa i oficial | Cap per a la sala. Convertiria la via 1 en un mostreig aleatori de veritat | 0 € | Ja descrita a la fase 1. Cal la sala, i tractar una llista d'identitats |
| **Dades pròpies del promotor** (entrades venudes en dates anteriors) | Compra real | Només artistes ja programats | 0 € | Fora d'Instagram |
| **Google Trends per ciutat** | Interès de cerca | No comprovat si arriba a Sabadell | 0 € | **No provat avui** |

Si la sala coopera ni que sigui una vegada, la combinació **exportació de la sala + via 1** és la més forta: la mostra passa a ser aleatòria i només queda la incògnita de la cerca.

## 7. Fitxa comparativa

| | 1. Mostreig manual | 2. Enquesta de la sala | 3. Anuncis de Meta | 4. «Seguit per» propi | 5. Fora d'Instagram |
|---|---|---|---|---|---|
| Mesura | Seguiments reals | Preferència declarada | Modelitzat | Seguiments reals | Popularitat general |
| Unitat | Compte | Compte que respon | Compte (Centre de comptes) | Compte | Oient, subscriptor |
| Marc | Seguidors visibles de la sala | Qui veu les històries | Zona geogràfica | Seguits del promotor | Món o gran ciutat |
| Biaix principal | Ordre de la llista, privats, falsos negatius | Només actius | No és la sala; interès inexistent | Conveniència | No és local; només músics |
| Precisió | ±3 a ±6 punts amb 200–400, **si** la mostra és aleatòria | Depèn de les respostes | Ordres de magnitud | Desconeguda | Molt baixa a escala de sala |
| Temps (5 artistes) | 3–7 h | 24 h | 5–10 min | 5 min | 25 min |
| Cost | 0 € | 0 € | 0 € | 0 € | 0 € |
| Condicions | Ús manual normal | Conforme | Conforme | Conforme | Conforme |
| Depèn de propietaris | No | Sí | No | No | No |
| L'he pogut provar avui? | No (cal sessió) | No | No (cal compte publicitari) | No | Sí: resultat negatiu |

## 8. Proves que l'usuari pot fer en 30 minuts

Totes a mà, amb el compte propi, sense eines, sense seguir ningú i sense apuntar cap nom. Si surt qualsevol avís de límit, s'atura.

| Prova | Què fer | Què resol | Temps |
|---|---|---|---|
| **T1** | En 3 perfils on surti «Seguit per A, B i N més», obrir la llista de comuns, comptar-la i comparar-la amb el nombre indicat | Si el comptador és exacte (via 4) | 5 min |
| **T2** | A la llista de seguidors d'un artista candidat, obrir 20 comptes **públics** (se sap que el segueixen). A cadascun, cercar l'artista dins dels seus seguits. Apuntar quants surten | Sensibilitat de la cerca dins de seguits. **Si surten menys de 19 de 20, la via 1 no és fiable** | 10 min |
| **T3** | A la llista de seguidors de `@wakasabadell`: (a) fer lliscar 2 minuts i mirar si s'acaba aviat; (b) mirar si l'ordre sembla alfabètic, per antiguitat o posa primer coneguts; (c) cercar-hi 5 combinacions de dues lletres i veure si retorna resultats diferents i abundants; (d) de 30 comptes seguits, comptar quants són privats | Si hi ha manera de treure una mostra no esbiaixada, i el pes dels privats | 10 min |
| **T4** | A l'Administrador d'anuncis, en un esborrany **sense publicar**: punt a Sabadell amb radi de 3 km; escriure cada artista a la segmentació detallada. Apuntar si existeix i el rang d'audiència | Si la via 3 dona senyal per a aquests artistes | 5 min |

Lectura dels resultats:

- **T2 i T3 bé** → la via 1 és viable. Següent pas: pilot de 50 membres cronometrat, i després la mostra completa segons la simulació de Codex.
- **T3 malament** (llista tallada o ordenada, sense cerca útil) → la via 1 només val amb l'exportació oficial de la sala.
- **T2 malament** → no hi ha comprovació de pertinença fiable; queden les vies 2, 3 i 4.

Prova complementària si T2 va bé: agafar 20 membres que segur que segueixen l'artista i cercar-los dins dels **seguidors de l'artista**. Mesura la sensibilitat del sentit invers, l'únic que cobreix membres privats.

## 9. Incògnites crítiques

1. **Ordre i abast de la llista de seguidors d'un tercer a l'app.** Decideix si hi ha mostra representativa. Sense font; només T3.
2. **Sensibilitat de la cerca dins de seguits i dins de seguidors.** Decideix si un «no surt» vol dir «no el segueix». Només T2.
3. **Proporció de membres privats** entre els seguidors de la sala, i si el sentit invers funciona en artistes grans o verificats.
4. **Exactitud del comptador «i N més».**
5. **Existència d'interessos de Meta** per als artistes candidats, i amplada real dels rangs en una zona petita.
6. **Límits de navegació manual** abans que Instagram freni el compte.

## 10. Fonts

Llegides avui:

- Meta, `reachestimate`: <https://developers.facebook.com/documentation/ads-commerce/marketing-api/reference/ad-account/reachestimate>
- Meta, `delivery_estimate` (compte i conjunt d'anuncis): <https://developers.facebook.com/documentation/ads-commerce/marketing-api/reference/ad-account/delivery_estimate>
- Meta, cerca de segmentació: <https://developers.facebook.com/docs/marketing-api/audiences/reference/targeting-search>
- Meta, segmentació bàsica (radis): <https://developers.facebook.com/docs/marketing-api/audiences/reference/basic-targeting>
- Meta, audiències d'interacció: <https://developers.facebook.com/docs/marketing-api/audiences/guides/engagement-custom-audiences>
- Normes de la comunitat (secció de correu brossa), còpia d'Open Terms Archive: <https://github.com/OpenTermsArchive/pga-versions/blob/main/Instagram/Community%20Guidelines.md>
- YouTube Charts & Insights: <https://support.google.com/youtube/answer/9014376?hl=en>
- Songkick, cerca: <https://www.songkick.com/search?query=Papi+Gavi&type=artists>
- PiunikaWeb, límit de 7.500 (informes d'usuaris): <https://piunikaweb.com/2026/04/01/did-instagram-quietly-remove-the-7500-following-limit/>
- Metricool, límits (sense font oficial): <https://metricool.com/instagram-limits/>

No accessibles (només títol, redirecció o error): centre d'ajuda d'Instagram (`help.instagram.com/408167069251249`), ajuda de Meta per a empreses (`/business/help/182371508761821`, `/1679591828938781`, `/1665333080167380`), Transparency Center (correu brossa), canal de YouTube (pantalla de consentiment), TikTok (`@agavilanyt`), Bandsintown (403).

Només via resum de cercador, sense llegir la pàgina: registre de canvis de Meta d'octubre de 2021, guies de tercers sobre «Seguit per», fòrum de Spotify sobre les 5 ciutats, articles sobre la consolidació d'interessos i sobre el llindar de l'eina de superposició.
