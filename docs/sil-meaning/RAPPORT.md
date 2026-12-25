# Van waarneming naar kennis

25 december 2026. Meetplan vooraf: `PROTOCOL.md`. Bestanden: Discovery `2a539977` (A) en Signal Trace `4b579390` (B, tussenstand).

## Kern

De runs verzamelden de kennis al, maar lazen haar niet. SIL leest nu wat een versielijst **zegt**, volgens de regels van het CVE-formaat en zonder model. Uit dezelfde waarden komt dan een verhaal in plaats van "het veld is veranderd".

## Nagerekend

Jullie aantallen kloppen: 1.035 observaties, 25 vergelijkingen, 50 vragen waarvan 5 zonder bewijs, 68 meegenomen waarvan 53 zonder stap, 20 uitgesteld, 329 van 329 hashes. Het leesbare deel van beide exports is gelijk aan een nieuwe projectie van het bewijs eronder.

## Wat in de JSON zat en niet in het rapport

| Vondst | Record |
|---|---|
| Alle zes betekeniswijzigingen in de versielijst, waaronder een pakket dat op 17 december omkeerde van *affected* naar *unaffected* | CVE-2026-134923 |
| Binnen drie minuten werden 3.0.1, 3.1.0 en 4.0.0 vervangen door 14.0.0 tot en met 15.0.1. Over de oude versies zegt het record niets meer | CVE-2026-150432 |
| De auteur noemt een officiële oplossing; de kopie bij NVD toont alleen de basisscore | CVE-2026-150432 |
| GitHub had de nieuwe CVE al, met dezelfde score, terwijl de run vroeg wanneer GitHub hem zou overnemen | CVE-2026-159714, CVE-2026-143802 |

## Fouten die ik vond

1. **De controle keurde goede runs af.** Hebben twee pakketten dezelfde productnaam, dan bewaarde de controle er één. Veranderde alleen het andere, dan zag zij geen verschil en verviel de hele run. De echte Red Hat-versies geven precies die afkeuring. Dat verklaart waarschijnlijk waarom B op "interim" bleef staan; bewezen is dat niet, want het journal van B is er niet.
2. Losse commits van één partij golden als wijzigingen van elkaar.
3. Het moment van opslaan (`cna_updated_at`) leverde eigen vragen en eigen verzoeken op.

## Meting op dezelfde bestanden

| | Oud | Nieuw |
|---|---|---|
| Vragen in A | 50 | 21 |
| Waarvan beantwoord uit dezelfde run | 0 | 1 |
| Betekeniswijzigingen van Red Hat in het leesbare rapport van B | 0 van 6 | 6 van 6 |
| Hoofdconclusie van A | Verschil in notatie, als mogelijk verlies | Wat het Red Hat-record wel en niet zei |
| Verhalen uit A en B met een onjuiste bewering, na nalezen | – | 0 van 4 |
| Extra verzoeken | – | Hooguit 2 records per run volledig teruglezen, tot 9 bestanden per record |

De 50 → 21 is afgeleid door de nieuwe regels op de geëxporteerde vragen toe te passen. Het is geen nieuwe run. Weg zijn: 12 gewone adressen, 8 delen van een verhaal, 4 opslagmomenten, 3 losse commits, 3 keer dezelfde CVSS-basis en 1 opmerking van de methode over zichzelf. Eén vraag kreeg een antwoord en er kwamen 2 vragen bij. In de app staat elke groep met aantal en reden.

Bij het eerste nalezen waren twee zinnen fout ("since 21 December", en een periode zonder "at least"). Die zijn hersteld en vastgelegd in tests. Ik ben zelf de nalezer; onafhankelijk is dat niet.

## Keuzes

- `sil_meaning.py` staat in de SIL-laag. `ngbse/` is niet gewijzigd en blijft domeinonafhankelijk.
- Hergebruikt: ledger, gaps, seeds, vraagoverdracht, `cve-history` en de controle, die de lezing opnieuw maakt uit de bewaarde bestanden.
- Een LLM is niet nodig gebleken en niet toegevoegd.
- Wat de regels niet beslissen, heet "cannot be read with certainty".

## Grenzen

- Van 50 vragen is er 1 echt beantwoord. De meeste winst zit in minder herhaling, niet in meer antwoorden. "Waarom veranderde dit?" kan alleen de auteur beantwoorden.
- Alleen versielijsten in CVE-records worden op betekenis gelezen. GitHub, OSV en Linux-distributies nog niet.
- Vrije tekst wordt niet geduid.
- Leverancierspagina's zijn nog geen eigen eerste bron. Dat onderdeel van de opdracht is **niet uitgevoerd**.
- Bij tien of meer versies van een record leest de engine niet het hele verleden.
- Wat een scanner of team zag, staat niet in openbare bronnen. Er is geen gevolg en geen verlies vastgesteld.
- Geen uitspraak over eerder of beter dan NCSC.

## Live

Run 51803730973, commit `70fb902`: de proefrun slaagde en het bewijs is nagerekend, maar GitHub weigerde bijna alle verzoeken (27 verzoeken, 0 records). Hij zegt dus niets over het nieuwe deel.
De gewone testtaak werd in dezelfde run na vijf minuten afgekapt. De limiet staat nu op tien minuten; de testset duurt lokaal ongeveer vier minuten.
