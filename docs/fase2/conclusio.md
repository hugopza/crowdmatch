# Fase 2: conclusió

Data: 2026-12-20. Decisió de l'orquestrador (Claude Code, Opus 5.5) a partir de:

- [extensions-codi.md](extensions-codi.md): lectura del codi de Gramlens i Intersector (Claude, Sonnet).
- [github-empiric.md](github-empiric.md): xifres de *issues* de GitHub, de 2025 i 2026 (Codex, `gpt-6.2-sol`).
- [vies-alternatives.md](vies-alternatives.md): vies alternatives (Claude, Fable).
- [estadistica.md](estadistica.md): disseny estadístic i simulació (guió de Codex `gpt-6.3-astra`, interpretació de l'orquestrador).

## Veredicte

**El producte encara té sentit, però no està demostrat, i depèn de tres mesures que només es poden fer amb un compte
real d'Instagram.** Hi ha una via tècnicament viable i que respecta les normes: un **mostreig manual** de seguidors de
la sala, en què es comprova si cada membre segueix cada artista. Amb 400-800 membres, aquesta via permetria separar
els artistes que es diferencien en uns 5 punts. Amb un compte normal, però, no es pot automatitzar sense saltar-se les
condicions d'Instagram.

No hem pogut fer cap prova dins d'Instagram. Cap agent té ni ha de tenir un compte amb sessió iniciada. Les proves
són a la secció 3, per fer-les a mà.

## 1. Respostes a les preguntes de la fase 2

| Pregunta | Resposta | Evidència |
|---|---|---|
| Proves experimentals d'extensions i projectes | Codi llegit, no executat contra Instagram. El límit de Gramlens és un **pressupost propi de 350 peticions cada 24 h**, no un topall de la llista. Gramlens detecta llistes parcials amb un senyal del servidor (`should_limit_list_of_followers`); Intersector, no | Codi, amb fitxer i línia |
| Seguidors consultables des d'un compte normal | **No determinat.** Hi ha reports de 47-50 seguidors en perfils verificats, de 0 files en una llista de 13.520 seguidors, i de més de 1.000 en llistes pròpies. Cap font fixa la xifra per a una sala no verificada de 43K | *Issues* d'instagrapi i Instaloader, setembre i novembre del 2026 |
| Mostra representativa de seguidors de la sala | **Incògnita crítica.** Cap codi ni cap font defineix l'ordre de la llista; Gramlens demana cada llista amb un `rank_token` aleatori. Un prefix visible no es pot donar per representatiu | Codi i *issues*. Cal la prova T3 |
| Verificar si cada membre segueix un artista | Possible a mà: cercar l'artista dins dels seguits del membre. La fiabilitat no està mesurada, i hi ha falsos negatius documentats a l'API interna en comptes grans. Els membres privats no es poden comprovar així | Cal la prova T2 |
| Vies alternatives que respecten les normes | Estimacions d'anuncis de Meta: modelitzades i a escala de zona, no de seguidors de la sala. Senyals de cooperació: enquesta a les històries de la sala, estadístiques de l'artista. Spotify i similars no serveixen per a Papi Gavi | [vies-alternatives.md](vies-alternatives.md) |
| Marge d'error, biaixos, temps i cost | ±2 a ±5 punts amb n = 400. Distingir 5 punts entre artistes requereix n ≈ 400-800. Són 5-17 hores de feina manual i zero euros. **Un biaix diferencial pot invertir l'ordre sigui quina sigui n** | [estadistica.md](estadistica.md) |

## 2. Alternatives, ordenades

| Via | Mesura | Precisió per ordenar artistes | Temps / cost | Normes | Estat |
|---|---|---|---|---|---|
| **Mostreig manual de membres** | Seguiments reals d'una mostra de la sala | Bona per a diferències de 5 punts, si la mostra és aleatòria i la cerca és fiable | 5-17 h / 0 € | Ús normal, sense automatitzar | **Pendent de T2 i T3** |
| Exportació oficial de la sala + mostreig | El mateix, però la mostra surt de la llista completa i es pot fer aleatòria | La mateixa, sense el biaix de l'ordre | El mateix | Conforme | Depèn de la sala |
| «Seguit per … i N més» al compte del promotor | Seguiments reals, però dels comptes que segueix el promotor | Només per cribrar | 1 min per artista | Ús normal | Pendent de T1 |
| Estimacions d'anuncis de Meta | Interessos modelitzats a la zona de Sabadell | Orientativa, només si l'interès existeix | 5 min / 0 € | Conforme | Pendent de T4 |
| Enquesta a les històries de la sala | Preferència declarada dels qui responen | Bona per decidir, però no mesura seguiments | 1 dia / 0 € | Conforme | Depèn de la sala |
| Automatitzar el mostreig amb un compte | Seguiments reals | La mateixa que la manual | Hores | **Contrari a les condicions**; risc per al compte | Descartada |
| Seguir en massa una mostra i llegir «seguidors en comú» | Seguiments reals | Esbiaixada pels comptes privats | Setmanes | Notifica cada persona; xoca amb les normes de correu brossa | Descartada |

## 3. Protocol de prova manual (uns 30 minuts)

Fet a mà, amb el compte propi, sense extensions, sense seguir ningú i **sense apuntar cap nom**: només recomptes. Si
Instagram mostra qualsevol avís, s'atura.

| Prova | Què fer | Què decideix |
|---|---|---|
| **T1** | En 3 perfils on surti «Seguit per A, B i N més», obrir la llista de comuns i comparar-ne la longitud amb el número | Si el comptador és exacte |
| **T2** | A la llista de seguidors d'un artista candidat, obrir 20 comptes públics (que, per tant, el segueixen) i cercar l'artista dins dels seguits de cadascun. Repetir-ho amb un altre artista de mida molt diferent | **La sensibilitat de la cerca, per a cada artista.** Si en troba menys de 19 de 20, o si la xifra canvia molt entre artistes, la via manual no és fiable |
| **T3** | A la llista de seguidors de `@wakasabadell`: (a) lliscar 2 minuts i veure si s'acaba; (b) mirar si l'ordre sembla alfabètic, per antiguitat o amb coneguts primer; (c) cercar-hi 5 parells de lletres a l'atzar i veure si en surten resultats abundants i diferents; (d) de 30 comptes, comptar quants són privats | **Si es pot treure una mostra aleatòria.** La cerca per lletres a l'atzar seria la manera d'evitar el biaix de l'ordre |
| **T4** | A l'Administrador d'anuncis, en un esborrany **sense publicar**: Sabadell amb un radi de 3 km, i escriure cada artista a la segmentació detallada | Si existeix un interès per a cada artista i quin rang d'audiència dona |

**Com llegir el resultat:**

- **T2 i T3 surten bé** → la via és viable. Següent pas: un pilot de 50 membres, cronometrat, i després n ≈ 400.
- **T3 surt malament** → la mostra només pot sortir de l'exportació oficial de la sala.
- **T2 surt malament** → no hi ha una manera fiable de comprovar els membres. Queden la cooperació i les estimacions de Meta.

## 4. Què no s'ha fet i per què

- **No s'ha executat cap extensió ni cap projecte contra Instagram.** Calia una sessió personal o crear comptes, i les
  dues coses estan excloses pel requisit. Les xifres de GitHub són d'altres usuaris i no s'han mesurat aquí.
- **No s'ha desenvolupat ni el motor ni la interfície**, tal com es va demanar.
- **Codex va esgotar la quota** abans de redactar l'informe estadístic. El guió és seu; l'execució de comprovació i la
  redacció són de l'orquestrador.
