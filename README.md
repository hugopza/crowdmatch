# CrowdMatch

**Avui CrowdMatch no pot comptar seguidors reals d’Instagram perquè no hi ha cap font admissible. És un motor verificat amb dades sintètiques.** [Decisió de viabilitat](docs/viabilitat.md)

## Què calcula

Quants seguidors d’una sala també segueixen un artista? Si `A` és el conjunt de seguidors de la sala i `B` el de l’artista, el recompte és `|A ∩ B|` i el percentatge sobre la sala és `100 × |A ∩ B| / |A|`. Si `A` és buit, el percentatge no és aplicable.

## Estats del resultat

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

La CLI rebutja perfils reals. Per provar-ho, feu servir `node src/cli.ts <sala> <artista>`: `npm run` reprodueix l'ordre i els noms a la consola. L’extensió de Chrome no s’ha construït. El recompte agregat directe i la comprovació membre a membre queden fora d’abast. El motor manté els conjunts en memòria i limita per defecte la lectura a 10.000 pàgines per perfil.

## Estructura i documents

- [`src/`](src/) conté el motor, la captura paginada, el càlcul de la intersecció, la validació del resultat, la font sintètica i la CLI.
- [`tests/`](tests/) cobreix el motor, els perfils, el format i l’aïllament. Les [proves adverses](tests/adversarial/) posen a prova les garanties del contracte.
- [`bench/`](bench/) conté la mesura local i [`.github/workflows/`](.github/workflows/) conté la configuració de CI.
- [`docs/`](docs/) recull la [decisió de viabilitat](docs/viabilitat.md), el [contracte](docs/contracte.md), l’[auditoria d’InstagramMutualFollowerChecker](docs/auditoria.md) i els informes sobre [fonts oficials i proveïdors](docs/fonts/proveidors.md) i [extensions](docs/fonts/extensions.md).

## Autoria del treball

- **Claude Code (Opus 5.5)** va orquestrar el treball i va prendre la decisió de viabilitat.
- **Subagents Claude.** Fable va investigar les fonts, Opus va implementar el motor i Sonnet va fer l’auditoria i l’estudi de les extensions.
- **Codex.** `gpt-6.3-astra` va fer la crítica del contracte i la revisió final. `gpt-6.2-sol` va fer les proves adverses, la CI i el README. Les correccions de la revisió final també són de `gpt-6.3-astra`.

## Llicència

[ISC](LICENSE). Copyright (c) 2026 Hugo Perez.
