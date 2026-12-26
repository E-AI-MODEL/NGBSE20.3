# Reeksen waar geen versie in zit

26 december 2026. Aanvulling op `RAPPORT.md`. Echte records in de tests: `empty-ranges.json`.

## Wat er fout ging

Een CVE-record geeft een reeks met een begin (`version`) en een einde (`lessThan`). Volgens de [regels van het formaat](https://github.com/CVEProject/cve-schema/blob/main/schema/docs/versions.md) telt het begin mee en het einde niet. Zijn die twee gelijk, dan zit er niets in de reeks. Dat laatste volgt uit de regel; het document noemt het geval zelf niet.

Chrome schrijft bijna al zijn records zo:

```json
{ "version": "159.0.8154.58", "status": "affected", "lessThan": "159.0.8154.58", "versionType": "custom" }
```

`sil_meaning.py` las dit als "de genoemde versies zijn geraakt" en zei dat het lezen van de lijst genoeg was. Dat klopt niet.

## Wat er nu staat

- Zit in geen enkele genoemde reeks een versie, dan is de uitspraak `empty`: "named only in a range that starts and ends at the same version, and so holds none".
- Is alles standaard geraakt en zijn alle uitzonderingen leeg, dan is er niets uitgezonderd. De uitspraak is dan `all` en `matchable` is `default`.
- Staat zo'n reeks tussen gewone reeksen, dan blijft de uitspraak gelijk. De lege reeks staat apart in `empty`.
- `matchable` is bij de eerste en de derde regel `empty`: de lijst alleen is niet genoeg.
- De versies zelf blijven staan zoals ze geschreven zijn. Verandert Chrome 158 in 159, dan is dat nog steeds een wijziging.

De engine vult niet in wat de maker bedoelde. De tekst van een Chrome-record noemt de versies wel, maar vrije tekst wordt hier niet gelezen.

## Gemeten

Oude en nieuwe lezing naast elkaar op alle records van 2025 en 2026 met een productlijst (161.403), stand van 25 december 2026, commit `86505c5f65fa911751faf2ad1d71adea528b94c8`.

| | Records |
|---|---|
| `matchable` van `listed` naar `empty` | 5.265 |
| Waarvan Chrome | 5.114 |
| `matchable` van `listed` naar `default`, door alleen lege uitzonderingen | 5 |
| Elke andere verandering van `matchable` | 0 |
| Records waarvan de getoonde versies veranderden | 5, dezelfde als hierboven |

De regel over uitzonderingen kwam er na een opmerking van Codex bij PR #36. In die PR stonden deze 5 records nog als `empty`.

## Grenzen

- Alleen letterlijk gelijke waarden tellen. `2.0` en `2.0.0` worden niet gelijkgesteld.
- Dit zegt wat in het record staat. Wat een scanner ermee doet, is niet onderzocht.
- Een run van vóór deze wijziging die zo'n record bevat, geeft bij de controle met de nieuwe code een verschil. Controleer zo'n run met de code van zijn eigen commit. In `pilot/` staat er geen.
- Live gedraaid in CI (run 51952773815, commit `b472942`): het bewijs is nagerekend en klopt, en van 8 records is de versielijst gelezen. Er zat geen lege reeks tussen, dus het nieuwe deel is live nog niet geraakt.
