# Disseny estadístic per comparar artistes

Fase 2, 2026-12-20. Guió: [`research/simulacio.py`](../../research/simulacio.py) (Codex `gpt-6.3-astra`). Python 3.12,
només la llibreria estàndard, llavor fixa. Es reprodueix amb `python research/simulacio.py` (uns 40 s).
Codex va esgotar la quota abans d'escriure aquest informe. L'orquestrador (Claude Code, Opus 5.5) ha tornat a executar
el guió, ha obtingut els mateixos resultats i n'ha redactat la interpretació.

**Paràmetre:** `p_k = |A ∩ B_k| / |A|`, la proporció de seguidors de la sala que també segueixen l'artista `k`.
**Esquema base:** una mostra aleatòria de `n` membres de la sala, i per a cada membre es comprova si segueix cada artista.
**Tots els artistes es comproven sobre la mateixa mostra**, cosa que permet una comparació aparellada.

## 1. Precisió d'un sol artista (càlcul exacte)

Interval de Wilson al 95%, amb correcció per població finita (N = 43.000).

| p real | n = 200 | n = 400 | n = 800 | n = 1.600 |
|---|---|---|---|---|
| 2% | 0,8–5,0% | 1,0–3,9% | 1,2–3,2% | 1,4–2,8% |
| 5% | 2,7–9,0% | 3,3–7,6% | 3,7–6,7% | 4,1–6,2% |
| 10% | 6,6–14,9% | 7,4–13,3% | 8,1–12,3% | 8,7–11,5% |
| 20% | 15,1–26,1% | 16,4–24,2% | 17,4–22,9% | 18,2–22,0% |
| 40% | 33,5–46,9% | 35,3–44,9% | 36,7–43,4% | 37,7–42,4% |

Amb 400 membres, el marge és de ±2 a ±5 punts, segons p.

## 2. Comparar dos artistes (simulació aparellada, potència del 80%)

Membres necessaris per detectar una diferència de punts entre dos artistes, segons la correlació (rho) entre seguir-ne un
i seguir-ne l'altre:

| p (%) | rho | 2 punts | 5 punts | 10 punts |
|---|---|---|---|---|
| 10 | 0,0 | 4.000 | 800 | 300 |
| 10 | 0,6 | 1.600 | 400 | 100 |
| 40 | 0,0 | 8.000 | 1.600 | 500 |
| 40 | 0,6 | 4.000 | 700 | 200 |

**Ordenar cinc artistes sense cap error**, amb una correlació mitjana i separats per un pas de:

| Pas entre artistes | n = 200 | n = 400 | n = 800 | n = 1.600 |
|---|---|---|---|---|
| 1 punt | 9% | 21% | 42% | 70% |
| 2 punts | 30% | 58% | 85% | 98% |
| 5 punts | 84% | 97% | 100% | 100% |

**Lectura:** amb 400-800 membres es distingeixen bé els artistes que es diferencien en 5 punts o més. Els que estan a
1-2 punts l'un de l'altre no es poden ordenar amb una mostra que una persona pugui fer a mà. Per al promotor això és
suficient si l'objectiu és separar els artistes amb molta tirada dels que en tenen poca, però no per fer un rànquing fi.

## 3. Biaixos: el risc principal (simulació il·lustrativa)

Cinc artistes amb proporcions reals de 14 / 12 / 10 / 8 / 6%, i n = 800. Els paràmetres dels biaixos són **supòsits
triats per mostrar què pot passar**, no mesures:

| Mostra | Ordre correcte dels 5 | Declara (erròniament) que el 2n supera el 1r |
|---|---|---|
| Aleatòria (control) | 85% | 0% |
| Només el prefix visible, amb gustos diferents entre els seguidors recents | 0% | 100% |
| Només membres públics, quan seguir l'artista 1 es concentra en comptes privats | 0% | 100% |
| La cerca falla igual per a tots els artistes | 63% | 0% |
| La cerca falla més per a uns artistes que per a d'altres | 0% | 83% |
| Comptes inactius barrejats de manera uniforme | 77% | 0% |

Conclusions:

- **Un biaix comú a tots els artistes** (la cerca falla igual, comptes inactius) redueix les xifres, però conserva l'ordre.
  Per comparar artistes, és tolerable.
- **Un biaix que afecta els artistes de manera diferent** (la mostra és només de seguidors recents i els recents
  prefereixen un altre artista; els privats segueixen més un artista concret; la cerca falla més en un artista gran o
  verificat) **pot invertir l'ordre amb certesa, sigui quina sigui la mida de la mostra**. Augmentar n no ho arregla.
- **Mostrejar des del costat de l'artista no serveix.** Amb 799.000 seguidors i p molt petit, una mostra de 800 trobaria
  de mitjana 0,2 seguidors de la sala.

Per detectar els biaixos cal una **submostra de validació**. Per exemple, mesurar la sensibilitat de la cerca amb
comptes que se sap que segueixen l'artista, separadament per a cada artista, i comparar membres de diferents parts de
la llista.

## 4. Cost i temps

Fet a mà per una persona, a 15 s per comprovació i com a màxim 300 accions al dia per no forçar el compte (supòsits):

| Esquema, 5 artistes | n = 400 | n = 800 |
|---|---|---|
| Cercar cada artista dins dels seguits de cada membre | 2.000 accions, 8,3 h, 7 dies | 4.000 accions, 16,7 h, 14 dies |
| Obrir la llista de seguits de cada membre una sola vegada (≈3 pantalles) i mirar-hi els 5 artistes | 1.200 accions, 5 h, 4 dies | 2.400 accions, 10 h, 8 dies |

Es reprodueix amb: `python research/simulacio.py --section cost --n 800 --speed 0.0667 --limit 300`.
El cost en diners és zero. El cost real és el temps d'una persona, i a més la feina es pot dividir entre diverses
persones.

## 5. Recomanació

- **n ≈ 400 per a un primer pilot, i n ≈ 800 per decidir**, amb tots els artistes sobre la mateixa mostra.
- Declarar que «X té més tirada que Y» **només si l'interval de la diferència aparellada no inclou el zero**.
  Si l'inclou, dir que són equivalents.
- **Inviable si:** la mostra no pot ser aleatòria, la sensibilitat de la cerca canvia segons l'artista, o els membres
  privats són molts i no es poden comprovar d'una altra manera. Les proves manuals de [conclusio.md](conclusio.md)
  serveixen per saber-ho.
