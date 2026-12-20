# Viabilitat: seguidors compartits entre una sala i un artista

Data: 2026-12-20. Decisió presa per l'orquestrador (Claude Code, Opus 5.5) a partir dels informes enllaçats.

## Decisió

**No. Avui no podem saber quants seguidors de `@wakasabadell` segueixen `@agavilanyt` sense accés a cap dels dos comptes.**
Estat del contracte per a la parella de prova: **No verificable**.

Per tant, **no es construeix l'extensió de Chrome** (secció 8 del requisit). Es lliuren el motor provat amb dades
sintètiques, l'auditoria i l'evidència del límit. La CLI rebutja els perfils reals en lloc de donar cap xifra.

## Per què

| Via (ordre del requisit) | Resultat | Evidència |
|---|---|---|
| 1. Recompte agregat directe | Cap font l'acredita. Les que en donen, estimen | Influencers.club: `estimated_shared_rate`, «extrapolated from public engagement signals», i amb més de 2 creadors es calcula respecte del grup, no per parella. Modash, HypeAuditor i Yoloco no publiquen metodologia o es declaren estimació |
| 2. Dues llistes completes | Cap font acredita completesa; els proveïdors la neguen | API oficial de Meta: només `followers_count`, cap aresta de seguidors. GetSocialAPI: «rather than a guaranteed complete list», uns 50 seguidors en comptes verificats. Apify: «fewer profiles than the count displayed» |
| 3. Llista de la sala i comprovació membre a membre | No existeix cap operació «X segueix Y» per a tercers | El substitut (cerca dins dels seguidors) només dona positius: «Instagram can return nothing … even when that account is a follower» (HikerAPI) |

Hi ha a més un bloqueig legal. Les condicions d'Instagram prohibeixen la recollida automatitzada «without our express
permission, regardless of whether … logged-in». Els proveïdors de llistes en depenen, i un declara treballar amb un
«managed account pool».

Detall i enllaços: [fonts/proveidors.md](fonts/proveidors.md), [fonts/extensions.md](fonts/extensions.md) i [auditoria.md](auditoria.md).

### Què s'ha mesurat i què s'ha inferit

| Afirmació | Tipus |
|---|---|
| L'API de Meta (v27.0) no llista seguidors ni fa interseccions | Documentació primària, llegida per dos agents per separat |
| L'*overlap* d'Influencers.club és estimat i es calcula respecte del grup | Documentació primària, llegida per dos agents per separat |
| Les llistes dels proveïdors són incompletes | Afirmació concordant de quatre venedors, **no mesurada**: provar-ho exigia crear comptes i fer recollida automatitzada |
| `@wakasabadell` és «Waka Sabadell Festivals», amb 43K seguidors | Mesurat: una petició pública sense sessió. Total **arrodonit** |
| `@agavilanyt` és «Papi Gavi», amb 799K seguidors | Mesurat igual. Total **arrodonit** |
| El perfil amb més risc de cobertura parcial és `@agavilanyt` | Inferit: és 18 vegades més gran i és el candidat a tenir insígnia de verificat |
| Les extensions (Gramlens, Intersector) necessiten la sessió de l'usuari | Documentació dels venedors. Gramlens admet que les llistes d'altres comptes poden sortir incompletes |

L'informe previ de Lookfluence analitza *likes* i declara cobertura parcial. **No permet afirmar** ni un recompte ni
que hi hagi zero seguidors en comú.

Cal que el promotor confirmi el perfil de la sala. El nom mostrat és «Waka Sabadell Festivals», i la premsa del febrer
de 2026 anunciava el tancament de la sala per a l'abril.

## Registre d'intents (només agregats)

| Font | Data | Peticions | Cost | Resultat | Motiu de finalització |
|---|---|---|---|---|---|
| Pàgines públiques dels dos perfils | 2026-12-20 | 2 | 0 € | Identitat i totals arrodonits | Sense llistes: cap via admissible |
| Documentació de Meta, proveïdors i extensions | 2026-12-20 | Lectura web | 0 € | Cap font acredita completesa | Bloqueig documental i de condicions |
| Proveïdors de llistes (GetSocialAPI, HikerAPI, Apify) | — | 0 | 0 € | No executat | Calia crear compte i fer recollida automatitzada fora de les condicions |

No s'ha descarregat cap llista de seguidors ni s'ha registrat la identitat de cap seguidor.

## Capacitat

**Comparacions completes i fiables demostrades al dia: zero.** El cost i la durada per comparació verificada encara
no s'han pogut determinar, perquè no hi ha cap font que les produeixi.

El benchmark local només mesura el càlcul en memòria, **no és capacitat d'Instagram**:

| Identificadors per banda | Càlcul local | Font sintètica | Total | Pic RSS (en repòs) |
|---|---|---|---|---|
| 100.000 | 81 ms | 39 ms | 147 ms | 102 MiB (61 MiB) |
| 1.000.000 | 1.325 ms | 285 ms | 1.796 ms | 318 MiB (61 MiB) |

Node 24.18.0, Windows x64, pàgines de 1.000 identificadors, cada mida en un procés nou, resultat esperat (25%) comprovat.
Ordre: `npm run bench`. Els temps varien segons la càrrega de la màquina (en una altra execució, 100.000 IDs: 88–301 ms de càlcul).

A tall d'ordre de magnitud: el repositori auditat pagina 50 seguidors cada 1,5 s, cosa que són unes 8,3 hores per a un
milió. El coll d'ampolla seria la font, no el càlcul.

## Què caldria per desbloquejar-ho

| Pas | Cost | Què aportaria | Límit |
|---|---|---|---|
| Preguntar per escrit la metodologia a Influencers.club, Modash i HypeAuditor | 0 € | Si algun acredita llistes completes, reobre la via 1 | Cap fins que hi hagi resposta verificable |
| App de Meta amb Business Discovery | 0 € i revisió de l'app | Denominador exacte, si tots dos perfils són professionals | No dona la intersecció |
| Exportació oficial de les dades feta pels dos propietaris | 0 € | Llistes completes d'origen oficial, consumibles amb una font nova | Incompleix la condició 1: depèn dels propietaris i no val per a parelles arbitràries. Dues exportacions fetes en moments diferents donen una intersecció entre captures; per arribar a «Verificat» caldria acreditar un moment comú |
| Compte de prova en un proveïdor de llistes i dues crides sobre `@agavilanyt` | 0 € i un compte nou | Descartaria la via de llistes si queda tallada a la primera pàgina | Fora de les condicions d'Instagram; com a màxim arribaria a «Parcial». **Decisió de l'usuari; no s'ha fet** |

Reprendre l'extensió només té sentit si apareix una font que acrediti cobertura i coherència temporal.
El motor no s'hauria de canviar: n'hi ha prou d'implementar `FollowerSource`.
