# Diagnose van nuggets.py (niet gewijzigd)

Het bestand staat in `E-AI-MODEL/finding-and-footnote`, `backend/sil_explorer/nuggets.py`, gelezen op commit `e6e5fb3`. NGBSE20.3 heeft geen `nuggets.py`.

## Twee dingen met één naam

- `nuggets.py` zoekt opvallende **tekstvormen**: geheimen, adressen, verborgen tekens, opdrachten, gecodeerde tekst.
- `gold.py` kiest **golden nuggets**: een feit dat over een voltooide keten opvalt.

Betekenisvolle bevindingen horen dus bij `gold.py`. `nuggets.py` aanpassen maakt van een observatie geen golden nugget.

## Tekort in nuggets.py zelf

- `scan()` herkent gecodeerde tekst aan de vorm en geeft standaard "Found by its form. Not tested." De inhoud wordt niet gelezen. Bij dot-link was dat de belangrijkste waarneming van de run.
- De reden die erbij staat, "a picture, a certificate or test data", past niet bij leesbare JSON.
- Negen van de tien rijen in de runs over CVE-2026-143945 zijn e-mailadressen, meest botadressen. Ze staan onder de gecodeerde rij, maar verdringen wel de aandacht.
- Hooguit drie controles per run (`MAX_CHECKS`). De gecodeerde rij kreeg er geen; het rapport zegt niet welke van de twee redenen gold.

## Tekort eerder in de route

- **Alleen verandering telt.** `gold.py` start bij een vastgelegde wijziging of een stille leemte. Een tegenspraak zonder wijziging, zoals bij Red Hat of dot-link, kan geen kandidaat worden.
- **Openwall-reeks niet herkend.** `inquiry.py`, `target_of()` accepteert alleen `https://`. De drie Openwall-links zijn `http://`, dus de reeks viel buiten `shared_changes`. Daardoor leek één van drie gelijke gevallen bijzonder.
- **Toeval in de keuze.** `pipeline.py`, `ORIGIN_LOOKUPS = 2`: slechts twee adviezen kregen de vraag naar herkomst. Eén was van Red Hat en viel af als gewone route. De andere werd de nugget.
- **"A party that nobody names" is te sterk.** Het record noemt de partij wel: CVE Program Container.

## Advies

Eerst de route, dan de selectie. Het patchvoorstel herstelt alleen `target_of()`. Daarna is te meten of `gold.py` deze nugget nog kiest; dat is nog niet gedaan. Decoderen hoort in de motor, waar `machine_states` nu staat. `nuggets.py` kan die uitkomst later tonen.
