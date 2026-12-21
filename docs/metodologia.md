# Metodologia del radar estadístic

Codi: [`radar/detect.py`](../radar/detect.py) (versió de regles `RULES_VERSION = "stat-2026.12.21-1"`) i
[`radar/evaluate.py`](../radar/evaluate.py). Python 3.12, només la biblioteca estàndard.

## 1. Què mesurem i què no

- **Wikimedia Pageviews** (`pageviews_user`, visites d'usuaris per dia i edició): **atenció pública**. No és èxit
  musical, ni oients, ni vendes. Una polèmica fa pujar les visites igual que un èxit.
- El mercat és `LANG:es`, `LANG:ca`, `LANG:nl`, `LANG:en`: la **llengua de l'edició**, no el país dels lectors.
  `LANG:es` inclou Amèrica Llatina; no s'ha de llegir com «Espanya».
- **Deezer** `fans`: és un estoc (acumulat). El detector el converteix en flux (fans nous per dia). No té històric:
  només serveix de manera prospectiva a partir del 2026-12-21.
- MusicBrainz no és una sèrie; són esdeveniments i els usa el radar de context.
- Cap mètrica d'oients per ciutat: no hi ha font gratuïta.

## 2. Tractament de les dades

- **Point-in-time.** A la data `as_of` només s'usen files amb `available_at <= as_of` (el mateix filtre que
  `db.series`). El detector fa una consulta equivalent limitada als últims 120 dies per rendiment; una prova
  comprova que coincideix amb `db.series`.
- **Absent ≠ 0.** Un dia sense fila no existeix. Les mitjanes es calculen sobre els dies presents i la **cobertura**
  (dies amb dada / dies de la finestra) es reporta a part. Un article creat tard no té «zeros» abans de la creació.
- **Ancoratge.** Les finestres acaben a l'última dada disponible (`ref`), no a `as_of`, perquè la latència d'un
  dia de Wikimedia no compti com a forat. Si l'última dada té més de 7 dies, `score = None`.
- **Cobertura mínima.** Una finestra compta si té dada en almenys el 60% dels dies (5 de 7, 17 de 28, 54 de 90).
  Si no, la característica és `None`.
- **Estacionalitat setmanal.** Wikipedia té patrons per dia de la setmana. Les mitjanes són **equilibrades per dia
  de la setmana** (mitjana de les 7 mitjanes diàries) quan hi són tots, i les finestres són múltiples de 7. La
  volatilitat compara cada dia amb el mateix dia de la setmana anterior.

## 3. Característiques

Totes es calculen per parell (artista, mercat) amb la font principal (`wikimedia/pageviews_user`, després
`deezer/fans`).

| Característica | Definició |
|---|---|
| `mean_7`, `mean_28`, `mean_90` | Mitjana equilibrada de la finestra que acaba a `ref` |
| `base_28` (volum inicial) | Mitjana dels 28 dies anteriors als últims 28 |
| `growth_abs_28` | `mean_28 − base_28` |
| `growth_rel_28` | `log((mean_28 + k) / (base_28 + k))`, k = 10 visites/dia |
| `growth_rel_7` | El mateix amb `mean_7` (informatiu) |
| `accel` | `growth_rel_28` menys el creixement dels 28 dies anteriors (requereix 84 dies) |
| `persistence` | Fracció de les 4 últimes setmanes amb mitjana > `(base+k)·1,15 − k` (cal ≥ 3 setmanes conegudes) |
| `volatility` | Desviació típica de `log((v_t+k)/(v_{t−7}+k))` als últims 28 dies (cal ≥ 10 parells) |
| `top3_share`, `peak_ratio` | Quota de l'excés sobre la base que aporten els 3 dies més alts; màxim / mediana (escala +k) |
| `concentrated` | `top3_share ≥ 0,5` i `peak_ratio ≥ 3` |
| `isolated_spike` | Concentrat i la setmana actual ja ha tornat a la base (`mean_7` dins de +15%) |
| `weekly_amplitude` | (dia més vist − dia menys vist) / mitjana, a 90 dies |
| `coverage_*`, `staleness_days`, `history_days` | Cobertura per finestra, dies des de l'última dada, antiguitat de la sèrie |
| `eligible` | `mean_28 ≥ volum mínim` (20 visites/dia; 10 fans nous/dia) |

**Bases petites.** El pseudocompte k = 10 fa que passar de 2 a 4 visites/dia doni `log(14/12) = 0,15` i no un
+100%; passar de 50 a 100 dona 0,61. El volum mínim (20 visites/dia ≈ 560 en 28 dies) és una hipòtesi: per sota,
uns pocs lectors (editors, l'entorn de l'artista, bots residuals) dominen la sèrie. El creixement amb base 0 és
finit.

## 4. Regles

Puntuació ≠ probabilitat. Serveix per ordenar; no diu «x% de probabilitat de despuntar». Els pesos i llindars són
**hipòtesis declarades** abans del backtest. Canviar-ne qualsevol exigeix una nova `RULES_VERSION`.

### Variant A (referència)

- `score = growth_rel_28`.
- Salta si `score ≥ log(1,5)` (mitjana 28 d un 50% més alta, en escala +k) i `eligible`.
- Debilitat coneguda i provada: un pic d'un sol dia molt gran la fa saltar.

### Variant B (multisenyal)

`score = 1,0·peer_excess + 0,5·accel + 0,5·persistence − 1,0·volatility − 1,0·concentració`

| Component | Per què (hipòtesi) |
|---|---|
| `peer_excess = growth_rel_28 − mediana dels pars` | Treu la marea comuna (canvis de Wikipedia, temporada) |
| `accel` (0,5) | Un creixement que s'accelera és més precoç que un de constant |
| `persistence` (0,5) | Distingeix setmanes seguides per sobre de la base d'un sol episodi |
| `volatility` (−1,0) | Una sèrie sorollosa genera creixements falsos |
| concentració (−1,0 × `top3_share`, només si `concentrated`) | Penalitza el creixement que ve de 1–3 dies |

Salta si `score ≥ 0,6`, `eligible`, no `concentrated` i `persistence ≥ 0,5`. Un component no calculable pesa 0 i
es diu als motius.

**Pars.** Mateixa font, mètrica i mercat; mateix ordre de magnitud de la base (`floor(log10(base+k))`) i mateixa
etapa (sèrie de menys o més d'un any), a la mateixa data `as_of` i dins del mateix univers. Calen ≥ 5 pars.
Degradació: (mercat, mida, etapa) → (mercat, mida) → (mercat) → sense pars. Sense pars, `peer_excess` és el
creixement absolut i B s'acosta a A amb filtres de persistència i pics; ho diu als motius. Amb pocs artistes per
mercat (previsible a `LANG:nl` i `LANG:ca`), la mediana dels pars és sorollosa: un sol par fort canvia el resultat.

### Pic aïllat vs creixement sostingut

Un pic d'un dia que torna a la base (una notícia, un vídeo viral) té `top3_share` alt i `mean_7` de nou a la base.
Un creixement sostingut reparteix l'excés en molts dies i té persistència alta. Un pic concentrat **recent** (encara
no ha tornat) es marca «pendent de confirmar»: B no salta fins que hi hagi persistència.

## 5. Confiança i cobertura, separades del creixement

`confidence` no modifica la puntuació:

- **alta**: cobertura a 90 d ≥ 90%, última dada fa ≤ 2 dies i `eligible`;
- **mitjana**: cobertura a 28 d ≥ 75%;
- **baixa**: la resta, o article de Wikipedia enllaçat però no verificat (possible homònim);
- **desconeguda**: `score = None`.

`coverage` (28 d) i `staleness_days` es desen a cada `Signal`.

## 6. Biaixos i com es tracten

| Biaix | Tractament | Què queda |
|---|---|---|
| Mirar el futur | Filtre `available_at <= as_of`; variants externes s'executen sobre una còpia retallada a T; proves amb dades tardanes | `available_at` de Wikimedia és estimat (fet + 1 dia). Revisions retroactives de MusicBrainz: al backtest s'usa `published_at` i, si falta, l'esdeveniment no és datable |
| Supervivència / selecció d'univers | Univers definit amb regles aplicables a cada data i data d'entrada per artista (vegeu `validacio.md`) | Qualsevol univers construït avui amb fonts d'avui conserva part del biaix (articles esborrats, MBID fusionats) |
| Autocorrelació de finestres superposades | Precisió amb IC de bootstrap per blocs de `ceil((h+28)/7)` setmanes; comptatge per parells únics; Wilson es dona com a «ingenu» | Amb pocs blocs l'IC és ample: és l'honest |
| Estacionalitat setmanal | Mitjanes equilibrades, finestres de 7·n dies, volatilitat dia a dia de la setmana | Estacionalitat anual (estiu, Nadal, festivals) no es modela; la comparació amb pars la mitiga |
| Llançaments | El detector no els veu; un llançament previst explica un pic. El radar de context els aporta | Un pic per llançament d'un artista ja gran no és «despuntar»: el límit `CAP_BASE` el treu de l'univers |
| Triple recompte | Una sola plaça per artista al top-5 encara que pugi a `es`, `ca` i `en`; una sola font per parell | Context i estadística poden reaccionar al mateix fenomen: no s'han de sumar com a evidències independents |
| Homònims | Article no verificat ⇒ confiança baixa i motiu explícit | Si l'enllaç és incorrecte però marcat com a verificat, no es detecta |
| Comparacions múltiples | Horitzó principal declarat (60 d); A–E amb el mateix univers, dates i pressupost; disseny i prova separats | Amb 5 variants i 3 horitzons, alguna «guanyarà» per atzar al període de disseny |

## 7. Criteris per retirar un senyal

- **Pic aïllat**: `isolated_spike = 1` ⇒ es retira de les alertes de creixement (pot quedar a «seguiment»).
- **Dada antiga** > 7 dies ⇒ `score = None`.
- **Homònim** confirmat ⇒ s'elimina l'enllaç i el senyal.
- **Regla**: si al període de prova una variant no supera la taxa base (lift ≤ 1 amb l'IC per blocs incloent-hi 1)
  a l'horitzó principal, es deixa de mostrar a l'informe i queda només al registre prospectiu.
- **Prospectiu**: si, després de 26 setmanes de registre, la precisió real queda per sota de la taxa base, la
  versió de regles es retira.

## 8. Radar de context

El disseny complet és a [context.md](context.md). En resum:

- **Fonts.** Col·laboracions i llançaments confirmats de MusicBrainz (amb data de l'esdeveniment, però sense
  data de publicació) i metadades d'articles de GDELT (títol, URL, domini, `seendate`). No es desa cap article.
- **Identificació.** Un article només s'assigna a un artista si el nom hi apareix com a frase completa i, per
  a noms d'un sol mot (Saiko, Quevedo), hi ha pistes musicals o col·laboradors coneguts. Els possibles homònims
  es guarden apart i només serveixen com a evidència contrària.
- **Deduplicació.** Notes amb títols semblants en 7 dies formen un clúster i compten com una sola font.
- **Verificació.** `confirmed` (font primària o MusicBrainz), `attributed`, `rumor`, `interpretation`. Un
  rumor sol té el pes limitat i mai genera una recomanació forta.
- **Tres moments.** Data de publicació, primera observació i data de l'esdeveniment es guarden per separat.
  En backtest, un esdeveniment de MusicBrainz es considera visible 30 dies després de la seva data
  (aproximació conservadora, perquè MusicBrainz no diu quan es va saber).
- **Variants.** C = B multiplicada per un factor de context; D = C amb un model que pot descartar homònims o
  reclassificar notícies sense tipus (mai pujar-ne la verificació); E = només context. Sense clau d'API, D
  no s'executa i la resta funciona igual.
- **Explicació d'una alerta.** Es llisten els esdeveniments dels 21 dies previs i també l'evidència contrària
  (polèmiques, homònims, notícies no musicals, rumors). Si no hi ha res verificable: «causa desconeguda».
  La coincidència de dates mai es presenta com a causa.
