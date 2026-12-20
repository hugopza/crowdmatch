# Contracte del resultat

Tipus: [`src/types.ts`](../src/types.ts).

**Verificat** només si es compleixen TOTES les condicions:

1. La font acredita cobertura completa i no estima res.
2. Els dos conjunts fan servir el mateix espai d'identificadors estables.
3. La paginació acaba sense bucles, límits, quotes ni errors.
4. Els identificadors únics observats són iguals al total **exacte** declarat (condició necessària, mai suficient).
5. L'ID immutable i la revisió de cada perfil són els mateixos a l'estat inicial, a **cada pàgina** i a l'estat final.
   Una revisió no es reutilitza mai, ni si la llista torna a un estat anterior. `null` no acredita res.
   Ordre per parella: estat A, estat B, pàgines A, pàgines B, estat B, estat A. Així hi ha un interval comú en què tots dos conjunts eren vàlids.
6. Els dos perfils tenen IDs diferents.

**Parcial**: no és verificat, però hi ha ≥ 1 coincidència demostrable entre captures.
«S'han observat N coincidències. Total desconegut.» Sense percentatge i sense afirmar que siguin simultànies.

**No verificable**: la resta. Mai s'hi dona cap xifra de coincidències.

**Precedència.** Aquests motius donen sempre «no verificable», encara que ja s'hagin vist coincidències:
`CANCELLED`, `INVALID_DATA`, `ESTIMATED_SOURCE`, `INCOMPATIBLE_IDS`, `PROFILE_CHANGED`, `SAME_PROFILE`.

Amb diversos artistes, les pàgines de la sala es llegeixen una sola vegada, però l'estat de la sala es torna a comprovar
en tancar **cada** parella. El problema d'un artista, o un canvi posterior de la sala, no degrada les parelles ja tancades.

Els totals iguals s'exigeixen com a comprovació creuada encara que la font ja acrediti la cobertura: es prefereix un
fals «no verificat» a un fals «verificat».

Fora d'abast fins que hi hagi una font que ho justifiqui: recompte agregat directe i verificació membre a membre.

Privadesa: cap identificador en resultats, errors, logs o disc; les referències s'alliberen sempre (`finally`).

## Decisions d'implementació

Decidides per l'orquestrador sobre els dubtes que va plantejar l'agent del motor:

- **Pàgines repetides.** Una pàgina que no aporta cap ID nou i té la mateixa empremta que una d'anterior es tracta com
  a `CURSOR_LOOP`. És conservador a propòsit: un seguidor no pot aparèixer dues vegades en una llista real.
- **Ordre amb diversos artistes.** Es llegeixen tots els estats al principi. Llegir l'estat de cada artista just abans
  de les seves pàgines també seria vàlid i reduiria la finestra temporal. Es deixa com a millora, perquè no afecta cap
  fals «verificat».
- **Estadístiques per parella.** Inclouen les lectures compartides de la sala: no s'han de sumar entre parelles.
- **Canvi de revisió a mitja lectura.** Es continua llegint per poder donar un «parcial». Amb una font de pagament, s'hauria
  d'aturar abans per estalviar quota.
- **Comptes més grans del que cap en un `Set`** (uns 16,7 milions d'IDs): acaben en «no verificable», mai en un fals
  «verificat». El límit per defecte de 10.000 pàgines per perfil s'activa abans.
