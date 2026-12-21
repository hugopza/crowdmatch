# CrowdMatch

CrowdMatch compta les coincidències entre dues llistes de seguidors que aporteu. L’eina no descarrega llistes d’Instagram.

## Comparar dues llistes

Cada propietari ha de sol·licitar l’exportació del seu compte d’Instagram des de **Configuració → Centre de comptes → La teva informació i permisos → Descarrega la teva informació**. L’opció també pot aparèixer com a **Exporta la teva informació**. Trieu el format **JSON**, la categoria **Seguidors i seguits** i l’interval **Tot el període**. Descomprimiu el ZIP i feu servir els fitxers de seguidors, com ara `followers_1.json` i `followers_2.json`. [Ajuda oficial d’Instagram](https://srt.facebook.com/help/instagram/181231772500920/)

L’exportació aporta noms d’usuari, que poden canviar i, per tant, no són identificadors estables. Guardeu aquests fitxers fora del repositori o al directori local `llistes/`, que Git ignora. Eviteu pujar cap exportació o llista real al repositori.

Amb Node.js 24 o superior, podeu reproduir el cas amb els fitxers sintètics inclosos.

```sh
npm run comparar -- --sala examples/sala.json --artista examples/artista.csv
```

Passeu tots els fitxers d’una mateixa llista darrere de `--sala` o `--artista`. Repetiu `--artista` per comparar la mateixa sala amb un altre artista. Si sabeu els totals de seguidors, indiqueu-los amb `--total-sala N` i `--total-artista N` (després del grup de fitxers de l’artista corresponent).

També podeu aportar fitxers de text amb un perfil per línia o CSV d’una sola columna. En un CSV amb capçalera es fa servir la primera columna reconeguda entre `username`, `usuari`, `user`, `id` i `pk`. Sense capçalera, les entrades formades només per dígits es llegeixen com a identificadors numèrics. Per indicar un nom format només per dígits, escriviu-lo amb `@`, amb l’URL del perfil o en una columna de noms. Les dues llistes han de fer servir el mateix tipus d’identificador.

El recompte i els percentatges s’apliquen als perfils únics aportats. Cada percentatge es calcula sobre la llista corresponent. Les llistes poden ser incompletes o correspondre a moments diferents. Les dates mostrades són les marques temporals més recents dels registres disponibles. El tractament es fa localment en memòria i la sortida conté només xifres i avisos, sense noms de seguidors.

## Què calcula

Quants seguidors d’una sala també segueixen un artista? Si `A` és el conjunt de seguidors de la sala i `B` el de l’artista, el recompte és `|A ∩ B|` i el percentatge sobre la sala és `100 × |A ∩ B| / |A|`. Si `A` és buit, el percentatge no és aplicable.

## Estats del resultat del motor amb una font connectada

- **Verificat.** Recompte exacte, percentatge quan és aplicable i interval de validesa comú. Calen dues llistes completes acreditades i sense estimacions, perfils diferents, identificadors comparables, paginació acabada sense incidències, totals exactes que quadrin amb els identificadors únics i revisions estables.
- **Parcial.** Hi ha com a mínim una coincidència demostrable entre captures. Es dona el nombre observat, sense percentatge ni garantia de simultaneïtat. El total és desconegut.
- **No verificable.** El total és desconegut i no es dona cap xifra de coincidències. Una cancel·lació, dades invàlides, una font estimada, identificadors incompatibles, un canvi de titular o el mateix perfil a les dues bandes imposen aquest estat.

Vegeu el [contracte del resultat](docs/contracte.md).

## Ús

Cal Node.js 24 o superior i npm.

- `npm ci` instal·la les dependències del fitxer de bloqueig.
- `npm run check` comprova els tipus i executa les proves.
- `npm run demo` executa tots els escenaris sintètics.
- `npm run demo -- <escenari>` executa l’escenari triat, per exemple `npm run demo -- basic`.
- `npm run bench` mesura el càlcul local en memòria amb dades sintètiques. La capacitat d’Instagram queda fora d’aquesta mesura.

Escenaris disponibles: `basic`, `invertit`, `disjunt`, `sala-buida`, `duplicats`, `bucle`, `truncat`, `subconjunt`, `estimat`, `incompatible`, `quota`, `error`, `canvi`, `cau-antiga`, `titular`, `mateix-perfil`, `cancelat` i `diversos`.

## Com connectar una font futura

Quan hi hagi una font admissible, implementeu [`FollowerSource`](src/types.ts) amb `getState` i `getPage` i passeu-la a `compare` o `compareMany` del [motor](src/engine.ts). Per obtenir un resultat verificat, la font ha de complir aquests requisits.

- Retornar el `profileId` immutable de cada perfil a l’estat inicial, a cada pàgina i a l’estat final. Els identificadors de seguidors han de ser estables i pertànyer al mateix espai (`idNamespace`).
- Retornar la revisió a la qual pertany cada estat i cada pàgina. Ha de canviar amb cada alta o baixa i no es pot reutilitzar, ni si la llista torna a un estat anterior. Una revisió `null` no acredita coherència temporal.
- Acreditar la cobertura completa (`attested-complete`), lliurar totes les pàgines sense estimacions i declarar un total exacte. Que el total coincideixi amb els identificadors únics és una comprovació necessària i cal acreditar la cobertura igualment.

## Privadesa i limitacions

El motor tracta els identificadors en memòria, sense escriure dades de les captures al disc ni als logs. Els resultats i els errors no exposen identificadors. El motor allibera les seves referències als identificadors en acabar, en fallar o en cancel·lar.

La CLI rebutja les consultes directes per nom de perfil (`node src/cli.ts <sala> <artista>`) amb el codi 2. `npm run` reprodueix l’ordre i els arguments a la consola. L’extensió de Chrome no s’ha construït. El recompte agregat directe i la comprovació membre a membre queden fora d’abast. El motor manté els conjunts en memòria i limita per defecte la lectura a 10.000 pàgines per perfil. [Decisió de viabilitat](docs/viabilitat.md)

## Radar d’artistes emergents (`radar/`)

Primera versió d’un radar local que cada matí proposa fins a cinc artistes per investigar, amb el mercat, el motiu i les evidències datades. Funciona amb Python 3.12 i només la biblioteca estàndard, sense claus i amb cost 0 €.

```sh
python -m radar daily              # ingesta, detecció, context i informe a reports/radar-AAAA-MM-DD.md
python -m radar daily --date 2026-12-21 --market LANG:es --genre urbana
python -m radar report             # regenera l’informe des de la base local
python -m radar evaluate           # comparativa A–E amb l’històric (uns 4 minuts)
python -m radar status
python -m radar pilot              # matriu de cobertura del pilot (reports/pilot-2026-12-21.md)
python -m radar importar-vendes FITXER.csv   # vendes agregades d'una sala (pilot/LLEGEIX-ME.md)
python -m unittest discover -s radar/tests -t .
```

- **Fonts que funcionen avui.** Visites diàries a Wikipedia (Wikimedia, des del 2015), identitat i col·laboracions de MusicBrainz, i Wikidata com a via alternativa d’identitat. Vegeu [fonts](docs/fonts.md).
- **Fonts descartades o pendents.** Deezer (els termes prohibeixen còpies locals), Spotify, YouTube, Last.fm (ara de pagament), Chartmetric i Soundcharts (de pagament). GDELT falla des de Python per un error de certificat TLS.
- **Mercat.** Wikipedia dona la llengua dels lectors (`LANG:es`), no el país. No hi ha dades gratuïtes per ciutat.
- **Base local.** `data/radar.sqlite` (ignorat per Git) desa només mètriques agregades i metadades. Una segona execució del mateix dia no duplica res.
- **Llista inicial.** `radar/seeds.csv` conté 20 artistes. La columna `wikidata` permet fixar a mà un identificador comprovat. El radar s’amplia sol amb col·laboradors recents (`--discover N`).
- **Contacte.** Amb la variable `RADAR_CONTACT` (URL o correu) Wikimedia admet 200 peticions/minut en lloc de 10.
- **Documents.** [Metodologia](docs/metodologia.md), [context](docs/context.md), [validació](docs/validacio.md) i [revisió de Codex](docs/revisio-codex.md).

## Estructura i documents

- [`src/`](src/) conté el motor, la captura paginada, el càlcul de la intersecció, la validació del resultat, la font sintètica i la CLI.
- [`tests/`](tests/) cobreix el motor, els perfils, el format i l’aïllament. Les [proves adverses](tests/adversarial/) posen a prova les garanties del contracte.
- [`bench/`](bench/) conté la mesura local i [`.github/workflows/`](.github/workflows/) conté la configuració de CI.
- [`docs/`](docs/) recull la [decisió de viabilitat](docs/viabilitat.md), el [contracte](docs/contracte.md), l’[auditoria d’InstagramMutualFollowerChecker](docs/auditoria.md) i els informes sobre [fonts oficials i proveïdors](docs/fonts/proveidors.md) i [extensions](docs/fonts/extensions.md).

## Autoria del treball

- **Claude Code (Opus 5.5)** va orquestrar el treball i va prendre la decisió de viabilitat.
- **Subagents Claude.** Fable va investigar les fonts, Opus va implementar el motor i Sonnet va fer l’auditoria i l’estudi de les extensions.
- **Codex.** `gpt-6.3-astra` va fer la crítica del contracte i la revisió final. `gpt-6.2-sol` va fer les proves adverses, la CI i el README. Les correccions de la revisió final també són de `gpt-6.3-astra`, i el mode de comparació de fitxers, de `gpt-6.2-sol`.

### Radar (desembre de 2026)

- **Claude Code (Opus 5.5)**: orquestració, contracte de dades (`model.py`, `db.py`, `http.py`), connectors de Wikimedia i Wikidata, procés d'ingesta, alertes, informe, CLI, integració, decisions sobre drets i correccions de la revisió.
- **Subagent Claude Opus**: detector estadístic, avaluació, `metodologia.md` i `validacio.md`. Escollit per a l'estadística i els biaixos.
- **Subagents Claude Sonnet**: verificació de fonts (`fonts.md`) i radar de context (GDELT, `context.py`, `context.md`).
- **Codex `gpt-6.2-sol`**: connectors de MusicBrainz i Deezer amb proves.
- **Codex `gpt-6.3-astra`**: revisió independent i repetició de l'experiment ([revisio-codex.md](docs/revisio-codex.md)).

## Llicència

[ISC](LICENSE). Copyright (c) 2026 Hugo Perez.
