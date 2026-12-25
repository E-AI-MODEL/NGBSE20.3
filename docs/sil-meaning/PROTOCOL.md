# Meetprotocol: van waarneming naar kennis

Vastgelegd op 25 december 2026, vóór de bouw. De exports zijn dan al gelezen; de verwachte uitkomst van de Red Hat-casus is dus bekend en telt als acceptatietest, niet als blinde meting.

## Vaste gegevens

| Naam | Bestand | SHA-256 |
|---|---|---|
| A | Discovery `2a539977` (voltooid, 12 uur) | `0efe070dbd197287362ffc17ea9ffb038ba5a3e87aa77a1e39dc038fac6737e4` |
| B | Signal Trace `4b579390` (tussenstand, geen voltooide run) | `3b4fd4cc410b10d39bfcf50374502afb1018bc88d5c7e18d2a00cf255eb5a534` |

Oud en nieuw lezen dezelfde bestanden, zonder netwerk en zonder extra verzoeken.

## Wat wordt geteld

1. **Vragen in A**: aantal; hoeveel over hetzelfde gaan als een andere vraag; hoeveel alleen over boekhouding gaan (tijdstempel, losse commit); hoeveel met een antwoord uit dezelfde run.
2. **Betekenis**: van de zeven versies van CVE-2026-134923 in B, hoeveel betekeniswijzigingen het leesbare rapport benoemt.
3. **Gelijk of anders**: positieve en negatieve gevallen, waaronder CVE-2026-150432 (zelfde basis), CVE-2026-93304 (zelfde grenzen) en een pakket dat alleen een andere naam kreeg.
4. **Foutpositieven**: elk verhaal dat uit A en B komt, wordt met de hand naast de waarden gelegd.
5. **Herleidbaarheid**: elke zin met een feit verwijst naar een waarneming in het bestand.
6. **Kosten**: extra verzoeken per run en rekentijd.

## Regels vooraf

- Een regel die geen telling verandert, gaat er niet in.
- Een vraag heet alleen beantwoord als een vaste regel het antwoord uit vastgelegde waarden haalt. Een uitgevoerde vraag is geen beantwoorde vraag.
- Wat niet zeker te lezen is, heet onbekend. Er wordt niet geraden.
- Verlies en gevolg worden nergens vastgesteld: daarvoor ontbreken waarnemingen bij ontvangers.
- Er is geen uitspraak over eerder of beter dan NCSC.
