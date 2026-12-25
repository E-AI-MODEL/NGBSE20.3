# Eerder signaleren, en één gebeurtenis één keer tellen

25 december 2026. Hoort bij pull request #34. Het meetprotocol (`PROTOCOL.md`) is vastgelegd in commit `0a576b5`, voordat de
lijst van NCSC-NL was gelezen en voordat de nieuwe route bestond.

## Kort

- SIL las van nieuwe CVE's alleen het laatste stukje van een lijst, en volgde er twee. Het leest nu per commit wat er nieuw is
  en houdt bij elkaar wat bij één publicatie hoort. Die publicatie heeft een vaste naam (auteur en adres), los van CVE-nummers.
- In een reconstructie van 28 runs zag de nieuwe eerste stap 11 van de 17 NCSC-adviezen voordat NCSC publiceerde. De oude stap zag er 0.
- **Dat is geen bewijs dat SIL eerder is dan NCSC.** Het laat alleen zien wat een run had kunnen lezen. Het bewijs vraagt
  metingen vooruit, met minstens 30 adviezen (`sil_early.py`).
- Een lijst die één issue of commit noemt, vulde de ruimte voor alle andere partijen. Die telt nu als één gebeurtenis.

## Wat klopte van de vooraf genoemde bevindingen

De export waarop die bevindingen rusten (run `dbb0e039…`) was niet beschikbaar. De getallen daaruit (207 van 215, 822 van
1.197, 10 van 217) zijn dus **niet nagerekend**. De mechanismen zijn onderzocht op een eigen run over zeven dagen.

| Bevinding | Oordeel | Waarop het rust |
|---|---|---|
| Eén repository vult de ruimte voor relaties | Bevestigd | Eén issue gaf bijna alle 22 vragen over beweringen en 46 uitgestelde relaties |
| "Conflict" bij NVD op hetzelfde moment | Weerlegd als conflict | Het waren losse regels in het wijzigingslog met dezelfde tijd |
| Lege CPE-lijst is een tegenspraak | Weerlegd | NVD had het record nog niet geanalyseerd |
| CVE-2026-93304 (wolfSSL) verschilt | Weerlegd | 4.7.0 tot en met 5.9.2 in beide bronnen, anders genoteerd |
| CVE-2026-150432 verliest informatie | Bevestigd als verschil | De auteur noemt dat er een officiële oplossing is; NVD en GitHub tonen alleen de basisscore |
| CVE-2026-159651: een partij "vormde" het advies | Weerlegd | GitHub had het niet beoordeeld; zulke adviezen vult een programma vanuit NVD |

## Wat er verandert

1. `sil_publications.py`: leest de commits van de CVE-lijst, bouwt elk nieuw record terug uit de wijziging en controleert het tegen
   de hash van git. Records van dezelfde auteur met hetzelfde adres zijn één publicatie.
2. De volgorde van volgen gebruikt alleen feiten die de auteur zelf noemt. Het is een keuze binnen een klein budget, geen oordeel over urgentie.
3. Eén issue of commit geeft één relatie, hoeveel records er ook in staan. Elk record houdt zijn eigen waarneming.
4. Gebeurtenissen op hetzelfde moment krijgen elk een eigen naam. Een echt conflict tussen twee waarden blijft zichtbaar.
5. `sil_verify.py` bouwt de publicaties opnieuw op uit de bewaarde antwoorden.
6. Een geweigerde bron bij het nalopen van een oud dossier stopte het hele rapport. Die fout stond al op `main` en kwam in een live run naar boven.

Er is geen nieuwe engine, geen score en geen nieuwe dienst. NCSC-NL is nergens een bron voor een eerste signaal.

## Meting

Reconstructie: 28 gesimuleerde runs van 12 uur, 17 getelde adviezen. Bij 16 daarvan stond een CVE eerder in de CVE-lijst.

| | Oud | Nieuw | Volgorde op toeval |
|---|---|---|---|
| Gezien vóór NCSC | 0 | 11 | 11 |
| Gevolgd vóór NCSC | 0 | 6 | 0 |
| Verzoeken per run | 1 | 13 | 13 |

Lees dit met drie kanttekeningen:

- Alle 6 gevolgde adviezen komen uit **één** publicatie van Oracle. Dat is te weinig om de volgorde goed te noemen.
- Van de 56 gevolgde publicaties noemt NCSC er 54 niet. Dat maakt ze niet fout, want NCSC kiest voor Nederland, maar het is wel veel.
- Gemist zijn onder meer Barracuda, PHP, SonicWall, Adobe Photoshop en een door Apple gemelde misbruikte kwetsbaarheid.

Zelfde verzonnen geval, voor en na: 44 naar 8 vragen over beweringen, 5 naar 0 uitgestelde relaties, 296 waarnemingen in beide.

### IBM (apart, telt niet mee)

Drie records stonden op 23 december om 15:16 UTC in de CVE-lijst. NCSC-2026-0597 verscheen op 24 december om 08:45 UTC, 17,5 uur
later. Het bulletin van IBM draagt de datum 21 december. Of de inhoud er die dag al zo stond, is niet vast te stellen.

### Live

Run 51789872116, commit `f162e34`: 570 nieuwe records in 200 commits, daarvan 268 gelezen uit 246 publicaties; bewijs nagerekend met
`fetch_ci_pilot.py`. De lijst stopt bij 200 commits. Bij een venster van 30 dagen ziet een run dus alleen het nieuwste deel, en dat staat in het rapport.
Run 51791083789, commit `3c039ac`, **mislukte** door de fout onder punt 6.
Run 51793859764, commit `7b17a06`, slaagde technisch, maar GitHub weigerde 37 verzoeken en er is niets uit de CVE-lijst gelezen. Het rapport noemde dat
"0 new records". Dat is hersteld: een weigering staat er nu als weigering. In CI is GitHub zonder sleutel dus niet altijd bereikbaar.

## Afwijkingen van het protocol

- De feed van NCSC ging terug tot 16 december 14:04 UTC, niet tot 11 december.
- NCSC-2026-0585 telt niet mee: alleen versie 1.02 was te zien. Vier adviezen noemen geen CVE-nummer.
- In een eerste berekening telde bij "niet door NCSC genoemd" alleen het hoofdrecord. Dat is hersteld: alle records tellen.

## Wat niet is onderzocht

- Bronnen van makers zelf, zoals beveiligingspagina's en CSAF-feeds, zijn niet live geprobeerd. De omgeving liet dat niet toe.
- De stappen bij NVD en GitHub zijn niet na te spelen vanuit het verleden en ontbreken in de reconstructie.
- De beoordeling is een zelfbeoordeling.

## Voorstel voor de meting vooruit

1. Draai na de merge twee runs per dag met een venster van 12 uur, en bewaar de journals.
2. Lees NCSC-adviezen pas achteraf. `sil_early.py` neemt alleen gecontroleerde runs en vergelijkt het moment van eerste lezing met de eerste versie van het advies.
3. Tel per publicatie, niet per CVE, en noem altijd ook gemist, gevolgd zonder NCSC-advies en het aantal verzoeken.
4. Trek geen conclusie voor 30 adviezen. Pas de volgorde tussentijds niet aan.

## Acceptatie

- [ ] De volledige testset slaagt op de laatste commit.
- [ ] De live run slaagt en `fetch_ci_pilot.py` bevestigt het bewijs.
- [ ] Een gelijktijdig echt conflict blijft een vraag (`tests/test_sil_early.py`).
- [ ] Geen tekst zegt dat SIL eerder of beter is dan NCSC.
