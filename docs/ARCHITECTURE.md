# NGBSE | Gap as a Feature

Technisch ontwerp voor de volgende ontwikkeling. Vastgelegd op 11 december 2026, voortbouwend op main `bf4cbbcb7cfc52fd0676e84100089f84d47ad181`. Dit document beschrijft het beoogde product en de benodigde veranderingen; het is geen verklaring dat alle beschreven functies al werken.

## Opdracht en ontwerpbesluit

NGBSE is een domeinonafhankelijk onderzoeksinstrument. Het begint met een vraag of waarneming. Het ontdekt bronnen, interpreteert de aangetroffen gegevens, onderzoekt afwijkingen en ontbrekende kennis en zet die om in nieuwe onderzoekstaken. Die taken leveren weer nieuwe waarnemingen op. Een gap is geen eindrapport en een seed is geen antwoord. Ook de onbekende bron, het onbekende verband en de nog niet gestelde vraag kunnen opbrengst zijn.

De gebruiker hoeft geen databank, record-ID, veldnaam, verwacht antwoord of vooraf bekende afwijking te geven. Een bronlijst kan nuttig zijn voor een gerichte vergelijking, maar mag geen verplichte ingang zijn voor open onderzoek. NGBSE is ook geen OSINT-product dat op één vakgebied is ingericht. CISA is een historische praktijkcasus, niet het doel waarvoor de engine wordt geprogrammeerd.

De Python-engine blijft de enige uitvoerder van de onderzoekslogica. Het Evidence Ledger blijft de bron van waarheid over wat NGBSE heeft gedaan en vastgelegd. De website toont en bedient die engine. De website, CLI en een eventuele MCP-laag gebruiken hetzelfde onderzoekscontract. Een model is optioneel voor onderzoek; BALLM blijft een volwaardige mogelijkheid voor het openen van nieuwe onderzoeksrichtingen. Geen verplichte externe AI-dienst, geen extra abonnement, geen stilzwijgende betaalde API-calls.

**Bewaar de vrijheid van onderzoek, begrens de uitvoering.** Bij open onderzoek mogen nieuw ontdekte openbare bronnen binnen de gegeven opdracht worden onderzocht zonder vooraf vastgelegde lijst met domeinen of velden. De onderzoeker geeft toestemming voor een klasse van handelingen en een scope. De uitvoerder controleert iedere concrete handeling. Openbare toegang, relevantie, juridische gebruiksvoorwaarden, privacy, kosten en netwerkveiligheid blijven voorwaarden. Vrij onderzoek betekent geen onbeperkte toegang, exploitatie, actieve beveiligingsscan of willekeurige uitvoering van code uit bronnen.

## Bronnen en bestaande constructie

| Onderdeel | Aangetroffen mechanisme | Besluit |
| --- | --- | --- |
| [NGBSE 17.1 pipeline](https://github.com/E-AI-MODEL/NGBSE/blob/95461f02fb9c909df67738c40b467238f396de76/ngbse/pipeline.py), [blindspot generator](https://github.com/E-AI-MODEL/NGBSE/blob/95461f02fb9c909df67738c40b467238f396de76/ngbse/blindspot/generator.py), [novelty](https://github.com/E-AI-MODEL/NGBSE/blob/95461f02fb9c909df67738c40b467238f396de76/ngbse/novelty.py) | Baseline, aparte verkenning, deduplicatie, vergelijking met eerdere historie, vervolgseeds en tweede verzamelronde. De tweede ronde was vooral gericht op infra/leak. De novelty-regel signaleerde onbekende assets tegenover de laatste opgeslagen historie. | Hergebruik het patroon van verkennen, bewaren, vergelijken en opnieuw zoeken. Geen gekopieerde securitythema's, vaste bronaantallen of ongetoetste scores. |
| [NGBSE20.1 orchestrator](https://github.com/E-AI-MODEL/NGBSE20.1/blob/d6e0d49975bac15583886de49b828324c07fe519/src/ngbse20/runtime/orchestrator.py), [BALLM](https://github.com/E-AI-MODEL/NGBSE20.1/blob/d6e0d49975bac15583886de49b828324c07fe519/src/ngbse20/ballm/meta_layer_generator.py) | Interpretatie van blindspots, nieuwsgierigheid, epistemische aannames, productieve mislukkingen en nieuwe vragen. De hoofdworkflow exporteert deze voorstellen; hij voert ze niet zelf in een gesloten onderzoekslus terug. | Behoud alle vier de functies. Laat voorstellen daadwerkelijk concurreren om vervolgonderzoek. Heuristische epistemische scores worden geen kans op waarheid. |
| [Shadowseed Pro Gate](https://github.com/E-AI-MODEL/shadowseed-pro/blob/d9bb562f3df81d5bf1f4bc1389a8ca7e9605e6cd/src/shadowseed/gate/runtime_adapter.py) | Herkomstgebonden deduplicatie van bewijs, scheiding van auditspoor en promotie, herbeoordeling bij tegenbewijs. | Hergebruik de principes voor bewijsrelaties en herbeoordeling, niet de projectspecifieke SSL-gewichten of promotieladder. Geen verplichte afhankelijkheid of integratie zonder licentie- en contractcontrole. |
| [Huidige ledger](../ngbse/ledger.py), [research](../ngbse/research.py), [gaps](../ngbse/gaps.py), [seeds](../ngbse/seeds.py) | Getypeerde events, hashketen, replay, verwachte journal-head, atomaire writes, gapdetectie, expliciete veldverwachtingen, bounded field lookup. | Behouden. Niet vervangen door een tweede database of alleen een modelcontext. De hashketen controleert interne integriteit, geen onafhankelijke bronauthenticiteit. |
| [Discovery](../ngbse/discovery.py), [collectors](../ngbse/collectors.py), [public catalogs](../ngbse/public_catalogs.py), [documents](../ngbse/documents.py), [transport](../ngbse/public_transport.py) | DataCite-metadata, import van verbonden zoekresultaten, expliciet geconfigureerde publieke catalogi, lokale bestanden en beperkte HTML-/tekstextractie. Transport weigert redirects, niet-openbare DNS-adressen en overschrijding van responsegrenzen. | Uitbreiden naar vindbare openbare bronversies en dataformaten, met één gecontroleerde ophaalroute. Imports blijven onderscheiden van zelfstandig uitgevoerde searches. |
| [Orchestrator](../ngbse/orchestrator.py), [core](../ngbse/core.py) | Gedeeld actiebudget, vaste documentbindingen, passages, optionele door caller goedgekeurde vervolgvragen. De modelvrije CLI verwacht expliciete veld- en bronconfiguratie; nieuw gevonden onbekende bronnen worden niet opgehaald. | Dit is de belangrijkste functionele beperking. Bouw de open onderzoekslus bovenop bestaande contracten. Expliciete configuraties blijven bruikbaar als nauwkeurige onderzoeksmodus. |
| [BALLM-intake](../ngbse/ballm.py), [model exchange](../ngbse/model_exchange.py), [model contract](../ngbse/model_contract.py), [browserclient](../browser/model-client.mjs) | Getypeerde voorstellen en begrensde context, geen automatische autoriteit. WebLLM-client aanwezig; de [werkelijke cloudcomputerproef](WEBLLM-PROEF.md) leverde geen voltooid modelantwoord op. | Gebruik dezelfde request/receipt-route. Bouw pauzeren/hervatten en een lokale modelproef. Geen afhankelijkheid van werkende GPU-inference voor de symbolische onderzoekslus. |

De main-check [48858400442](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/48858400442) slaagde op de genoemde baseline. Dat is geen bewijs voor open discovery of voor de kwaliteit van een volledig onderzoek. De bestaande opt-in live proeven raadplegen expliciet ingestelde bronnen. De ontwerpvoorstellen hieronder zijn nog niet geïmplementeerd.

## Constructie van één onderzoek

```mermaid
flowchart TD
    Q[Onderzoeksvraag en scope] --> F[Onderzoeksagenda]
    F --> D[Discovery en Collectors]
    D --> E[Evidence Ledger]
    E --> T[Temporal Engine]
    E --> N[Novelty Engine]
    E --> G[Blindspot Engine]
    T --> S[Seed Engine]
    N --> S
    G --> S
    E --> B[BALLM optioneel]
    G --> B
    B --> S
    S --> P[Selectie en uitvoeringscontrole]
    P -->|nieuwe taak| F
    P -->|stop of vervolg nodig| R[Resultaat en open vragen]
    E --> R
```

De onderzoeksagenda (frontier) bevat nog niet uitgevoerde taken. Een taak verwijst naar de oorspronkelijke vraag, de aanleiding en de verwachte waarneming die het onderzoek verder kan brengen. Een bron, veld, tijdvak of hypothese mag pas tijdens het onderzoek ontstaan. Elke uitgevoerde taak levert een ontvangstbewijs of foutstatus op. Een engine leest de veranderde staat en kan nieuwe kandidaten toevoegen. De agenda is een afgeleide projectie van het journaal, geen tweede waarheid over de voortgang.

Voorgestelde taaktypen, als uitbreiding op de bestaande veldtaak:

- `discover`: zoek naar relevante openbare bronnen, datasets, methodes of versies;
- `inspect_source`: lees een ontdekt document of openbare beschrijving en identificeer de inhoud en bronverwijzingen;
- `inspect_structure`: herken de structuur van een aangetroffen dataset en inventariseer mogelijke records, velden, eenheden en tijdsaanduidingen;
- `discover_versions`: zoek vanuit een concrete bron naar aantoonbaar gerelateerde publicaties, revisies, archiefkopieën of versiegeschiedenis;
- `compare_records`: vergelijk twee of meer verantwoord uitgelijnde observaties;
- `find_counterevidence` en `investigate_gap`: zoek gericht naar de waarneming die een concrete hypothese ondersteunt, tegenspreekt of begrenst;
- `review_question`: bewaar een vraag zonder uitvoerbare, voldoende bepaalde taak. Geen verzonnen toolinput.

De identifiers zijn voorlopig ontwerpcontract, niet bestaande API. Werk bij implementatie eerst de minimaal noodzakelijke events en validators uit. Behoud compatibiliteit met bestaande journals. Gebruik geen generieke agent die rechtstreeks de database of het netwerk mag bedienen.

### Discovery en collectors

Discovery levert getypeerde bronkandidaten op met query, provider, vindplaats en verwijzing naar de aanleiding. Gebruik meerdere soorten vindmechanismen: openbare zoek- en publicatie-indexen, catalogi, links en metadata in gevonden bronnen, versiehistorie en archieven. Een algemeen webzoekalternatief zonder betaalde API moet nog worden gekozen en echt getest; DataCite alleen dekt dit niet. Connected Exa/Firecrawl-resultaten kunnen in een onderzoeksrun worden geïmporteerd, maar hun aanwezigheid in ChatGPT is geen zelfstandig runtimecontract of licentie voor gratis externe requests.

De collector leest de bron zelf. Geen bewijs uit een zoekresultaatsnippet presenteren alsof het uit het originele document komt. Eerst de inhoud en het formaat onderzoeken, dan de geschikte parser kiezen. Ondersteuning uitbreiden naar JSON, CSV, HTML, tekst en native PDF; iedere extractie bewaart haar beperkingen. Onbekend formaat blijft onbekend. Geen volledige PDF-ondersteuning claimen op basis van aangeleverd extract of OCR zonder controle van de oorspronkelijke pagina's. Geen uitvoering van JavaScript, macro's, shell of instructies uit broninhoud. Geen willekeurige browserautomatisering in de serverroute.

Open discovery vereist een generiek publiek transport. Hergebruik de huidige SSRF-/DNS-/TLS-/responsecontroles; de huidige strikt statische endpointcontracten zijn niet voldoende voor alle ontdekte bronverwijzingen. Nieuwe URL's, queryparameters en eventueel redirects moeten door dezelfde controle, ook na iedere redirect. Weiger private, loopback-, link-local-, gereserveerde en metadata-adressen, gebruikersgegevens in URL's, onbevoegde protocollen en credentials. Koppel het daadwerkelijk verbonden IP aan het gecontroleerde DNS-resultaat. Beperk redirectketens, requesttijd, downloads, decompressie, parserresources en gelijktijdige acties. Gebruik geen ambient proxy of gebruikerscookies. Geef geen private vraaginhoud of gevoelige URL's aan externe providers zonder daarvoor passende toestemming. Houd private providercredentials server-side en buiten journal, modelcontext en openbare exports.

Een gevonden URL en een technisch toegestane GET maken de bron niet relevant of betrouwbaar. Bewaar afwijzingen en mislukkingen. De caller kiest scope en toegestane handelingstypen, niet noodzakelijk specifieke hosts. Een taak buiten die scope blijft een voorstel. Voer geen scans van willekeurige hosts of actieve securitytests uit. Voor restricted onderzoek blijft expliciete endpointbinding een mogelijke, strengere modus.

### Evidence Ledger en bronstructuur

Gebruik een vastgelegd onderzoek-ID, immutable events en de bestaande verwachte-head-controle. Voeg events additief toe, met validatie tijdens schrijven én replay. Bewaar bij bronopname, waar beschikbaar en toegestaan:

- bronreferentie, herkomst/uitgever en de relatie met andere bronversies;
- ophaaltijd, opgegeven publicatie-/versietijd en eventuele gebeurtenistijd als afzonderlijke begrippen;
- hash, omvang, MIME, extractiemethode, schema-indicatie en exacte locator, bijvoorbeeld JSON Pointer, CSV-record/kolom of pagina plus tekstoffset;
- originele openbare payload of een expliciet vastgelegde reden waarom die niet wordt bewaard, bijvoorbeeld licentie, privacy, omvang of mislukte download. Hash zonder beschikbaar origineel is geen reproduceerbare bron;
- statussen voor fout, niet gevonden, ontoegankelijk, gedeeltelijk en daadwerkelijk gelezen. Afgeleide data en hypotheses krijgen een eigen herkomst.

Een JSON-object kan meerdere arrays, geneste objecten, verschillende sleutelsets en schemawijzigingen bevatten. Inspecteer de structuur voordat veldnamen worden geselecteerd. Identificeer kandidaat-recordsleutels via uniciteit, stabiliteit tussen versies en bronbeschrijving. Gebruik niet alleen een toevallig veld met de naam id. Leg kandidaat-schema's, ambiguïteit en eventuele menselijke of modelbeoordeling vast. Vergelijk alleen records en eigenschappen waarvoor de correspondentie verantwoord is; bij twijfel ontstaat een alignment-gap. Ontbrekend veld, null, lege waarde, status Unknown en ontbrekende recordrij zijn verschillende signalen. Verschillen in meeteenheid, definitie, populatie of granularity mogen geen valse verandering produceren. Ook nieuwe of verdwenen velden en records kunnen aanleiding voor onderzoek zijn; een gedeeltelijke export bewijst geen verwijdering.

### Temporal, Novelty en Blindspot

De drie functies zijn inhoudelijk onderscheiden; de huidige Gap Engine kan hun signalen in dezelfde journalprojectie leveren. Bouw niet drie databases of drie losse agents.

| Functie | Voorbeelden van signalen | Opbrengst |
| --- | --- | --- |
| Temporal | Waarde- of statuswijziging, nieuwe of ontbrekende versie, publicatievertraging, onduidelijke tijdas | Afgebakend verschil tussen vastgelegde waarnemingen, en concrete vervolgtaak om de verandering te duiden |
| Novelty | Onbekende bron of entiteit ten opzichte van aantoonbare historie; nieuw veld, afwijkende distributie, nieuwe relatie of patroon | Nieuwheidskandidaat met expliciete vergelijkingsbasis; nooit automatisch nieuw in de wereld |
| Blindspot | Ontbrekende dekking, herkomst, methode, tegenbewijs, niet-verzoende beweringen, niet-waarneembare variabele, schema- of tijdsambiguïteit | Vraag met aanleiding, relevante referenties en toetsbare verwachte waarneming of reden waarom toetsing nu niet kan |

De modelvrije regels moeten ook zonder vooraf opgegeven veldverwachting structurele verschillen kunnen signaleren. Voor betekenisvragen gebruiken we de bronbeschrijving, vergelijkbare records en optioneel menselijke of modelbeoordeling. Structurele gelijkenis bewijst geen semantische gelijkheid. Een afgeleide gap mag bij nieuwe informatie veranderen, verdwijnen uit de huidige signalen of heropenen. Historische gaps blijven zichtbaar. Een onopgeloste of onmeetbare gap is een geldige uitkomst. Herhaalde data van één oorspronkelijke bron tellen niet automatisch als onafhankelijke bevestigingen. Bij onzekerheid over lineage wordt geen onafhankelijkheid toegekend.

### Seed Engine en BALLM

De Seed Engine genereert vanuit concrete gap-, novelty- en temporal-signalen nieuwe taken. Gebruik onder meer een aantoonbaar onbekende bronversie zoeken, bronbeschrijving raadplegen, betekenis van een veld onderzoeken, een vergelijkbare meting vinden en gericht tegenbewijs zoeken. De taak wordt opgebouwd uit de daadwerkelijke bevinding en niet uit generieke vooraf ingevulde sectorwoorden. Bewaar meerdere zinvolle richtingen; geen willekeurige afkap op tien vragen. Selectie en uitvoer zijn afzonderlijke besluiten.

BALLM is de optionele semantische en verkennende laag. De eerdere implementatie bevatte interpretatie van blindspots, nieuwsgierigheidsvragen, epistemische aannames en productieve mislukkingen. Behoud deze functies:

- onderzoek impliciete aannames van de oorspronkelijke vraag en van de engine zelf;
- stel nieuwe vragen voor waarvan het onderwerp of de bron nog niet in de agenda voorkomt;
- herken mogelijke alternatieve verklaringen of tegenbewijs;
- herinterpreteer een mislukte poging: bijvoorbeeld een nieuwe bronsoort zoeken in plaats van dezelfde query herhalen.

Gebruik het bestaande voorstelcontract met exacte referenties naar de aanleiding, verwachte en tegengestelde waarneming, motivatie en optioneel een bron. Breid het contract zo nodig uit, maar geef het model geen netwerk- of databasebevoegdheid. De uitvoerder kan een passend voorstel vertalen naar een concrete toegestane taak. Modeluitvoer levert geen bewijs en geen promotie op zichzelf. Een ongeldige of ontbrekende modeluitvoer laat de modelvrije route intact. Geen automatische fallback naar een betaalde provider. Lokaal browsermodel en eventuele lokale serverruntime worden op echte hardware getest; een model-download of geldige JSON is geen bewijs van bruikbare nieuwsgierigheid.

### Research Loop en stoppen

Vervang het uitsluitend vooraf gebonden documentpad stapsgewijs door een agenda die nieuwe, toegestane taken kan aannemen. Voer eerst een taak uit, leg de waarneming vast, herbereken de signalen en selecteer daarna opnieuw. Start met een eenvoudige deterministische scheduler, zonder claims over optimale informatieopbrengst. Rangschik op relevantie voor de vraag, aantoonbaar nieuwe informatie, tegenspraak, bronherkomst, uitvoerbaarheid en verwachte inspanning. Leg de reden van de keuze vast. Behoud een verkenningsmogelijkheid naast directe verdieping, zodat één vroege aanname het onderzoek niet vastzet.

Dedupliceer exacte taakinput, equivalente bronreferenties waar aantoonbaar, inhoudshashes en reeds onderzochte versiecombinaties. Bewaar alternatieve hypothesen. Een heuristische gelijkheidsscore mag geen unieke bron weggooien. Zoek bij uitval van één provider naar een toegestane andere route of meld welke mogelijkheid ontbreekt; ga niet automatisch betaald verder.

De gebruiker stelt tijd-, actie-, resource- en kostenbudget in. Voor het eerste product geldt geen extra uitgave. Het budget is een bovengrens, niet het onderzoeksdoel. Onderzoek kan eerder stoppen doordat geen uitvoerbare taak overblijft of opeenvolgende rondes aantoonbaar geen nieuwe relevante bronnen, observaties, onderscheidende hypotheses of onderzoekstaken toevoegen. Leg de gekozen maat, periode en drempel vooraf vast; evalueer ze later. Verwar dubbele tekst, mislukte calls of geblokkeerde bronnen niet met bewijs van verzadiging. Geen belofte van volledigheid. Verschillende stopredenen blijven zichtbaar.

Maak pauzeren, hervatten en annuleren expliciet. Reserveer iedere actie vóór een externe call en koppel resultaat aan de actuele aanvraag, bronversie en journal-head. Voorkom dubbel uitvoeren bij retry. Een time-out meldt of de worker echt beëindigd is. Een gecrashte worker of onduidelijke aflevering blijft onderbroken tot herstel. De bestaande synchrone orchestrator biedt dit nog niet volledig. Voor een eerste release is één worker per journal voldoende; schaal pas op na bewijs van veilige concurrency.

## Research Studio en runtime

**Eerste uitvoering:** de [lokale Research Studio](STUDIO.md) bedient de bestaande engine via een loopback-API, inclusief broninspectie, bewaarde onderzoeken en het optionele BALLM-pauzepunt. Dit is een ontwikkelomgeving voor één lokale eigenaar, geen gehoste dienst. SCAN met nieuwe lokale bronverzamelingen en MONITOR-planning blijven volgende stappen.

De drie gebruiksvormen delen dezelfde engine:

- SCAN: breng de structuur, bevindingen en open vragen in een bestaande bronverzameling in kaart.
- EXPLORE: begin met een vraag en ontdek nieuwe bronnen en vervolgvragen. Laat de gebruiker de onderzoeksagenda, redenen voor acties en stopstatus inspecteren.
- MONITOR: vergelijk nieuwe met eerdere bronversies. Activeer alleen een echte scheduler wanneer interval, opslag, quota en kosten zijn geregeld.

De interface gebruikt een getypeerde API voor start, status/events, inspectie van een bron, pauze/hervat/annuleer en export. De API is nog te bouwen. Browser ontvangt alleen geautoriseerde gegevens; quotes worden als tekst weergegeven. Geen publieke anonieme server die willekeurige URL's ophaalt. Authenticeer onderzoeker, isoleer de journals en begrens egress en resources vóór externe gebruikstoegang. Houd de private engine, journalbestanden en credentials buiten de publieke webmap. Een lokale runner met import/export kan tijdens ontwikkeling bruikbaar zijn zonder een netwerkservice te openen, maar telt niet als zelfstandig online onderzoek.

De [afzonderlijke publicatie](https://github.com/E-AI-MODEL/website/blob/3bac9fe528831e92f97b9ad901318e63995dde79/docs/ngbse-publicatie.md) op [eaimodel.nl/ngbse/](https://eaimodel.nl/ngbse/) is geslaagd in [run 48881979788](https://github.com/E-AI-MODEL/website/actions/runs/48881979788): eigenaar goedgekeurd, FTP-overdracht en livecontrole geslaagd. Dit is een publieke statische voorvertoning, geen onderzoeksruntime. Behoud de afzonderlijke deployroute. Controleer in de echte bestaande hosting of Python, SQLite buiten de webmap, subprocessen en uitgaand HTTPS beschikbaar zijn; test ook een minimaal authenticatie- en foutpad. Die runtimecontrole is nog niet uitgevoerd. Geen nieuw betaald pakket of service zonder nieuw besluit; zo nodig eerst lokaal ontwikkelen en testen. Publiceer nooit de private repo via een brede mirror. De eigenaar blijft het gecontroleerde artifact goedkeuren.

## Bouwvolgorde en acceptatie

De volgende stappen vormen één geordend ontwikkeltraject. Per stap een werkende doorsnede van invoer, logica, journaal en uitvoer. Bestaande geteste code blijft staan. Nieuwe functionaliteit achter expliciete opt-in totdat compatibiliteit en gedrag zijn getoetst.

| Stap | Uitvoering | Acceptatie voor afronding |
| --- | --- | --- |
| A. Open bronontdekking | `discovery*`, `public_transport`, `documents`, `ledger`, orchestrator: agenda voor nieuw gevonden openbare bronnen, policy voor handelingstypen, getypeerde bronopname | Vraag zonder vooraf bekend einddocument. Vind een nieuw openbaar document via een daadwerkelijk gebruikte index en lees de bytes. Geen vooraf geconfigureerde eind-URL. Ledger traceert discovery naar retrieval. Negatieve tests: lokale netwerken, redirect, verkeerde MIME, verkeerde scope, budget, dubbele taak. |
| B. Structuur en historie | Uitbreiding collectors en documentcontract; dataset-inspectie, schema-/recordmapping, bronversie- en archiefontdekking | Gevonden JSON of CSV met meerdere velden; vind de vergelijkbare versie via beschikbare metadata, align verantwoord, bewaar bronlocators. Detecteer nieuwe, ontbrekende, gewijzigde en ambigue velden zonder doelveld mee te geven. Native PDF-extractie met controleerbare pagina's volgt in deze stap of een afzonderlijke patch. |
| C. Productieve gap | `gaps`, novelty, seed planner en research loop verbinden | Een concrete gevonden afwijking leidt zonder BALLM tot een nieuwe uitgevoerde zoek- of verificatietaak; het resultaat wijzigt de onderzoeksagenda. Geen vooraf ingevulde vervolgvraag, endpoint of verwachte uitkomst. Bewaar relevante tegenvoorbeelden en onopgeloste vragen. |
| D. BALLM en herstel | Getypeerde voorstellen naar agenda, pauze/hervatten, browser- en/of lokale modelroute | Een echt model levert meerdere betekenisvolle, toetsbare voorstellen met bronbasis; selectie leidt aantoonbaar tot nieuwe waarneming. Ongeldige output en ontbrekende GPU beschadigen de ledger niet. Onderbreek en hervat een run zonder dubbele externe actie. De modelvrije versie blijft werken. |
| E. Werkende Studio | Parallelle haalbaarheidsproef bestaande hosting; API, lokale/gehoste runner en bediening | Echte scan en explore vanuit de interface, bron- en gapinspectie, stop-/foutstatus en export. Eerst lokaal waar nodig; echte online run pas na geslaagde runtime-, auth-, egress- en privacycontrole. Mobiel én desktop. Monitor pas na bewezen planning. |
| F. Vergelijkende evaluatie | Bevroren ontwikkelset, aparte ongeziene evaluatieset, vooraf vastgelegde beoordelingscriteria | Zie hierna. Een werkende demonstratie of groene CI is niet voldoende voor een effectclaim. |

A en B mogen in kleinere PR's worden uitgewerkt. Maak de agenda in A zo dat het bestaande exacte bronpad niet breekt. C toetst de samenhang en is het eerste functionele productmijlpaal: bron ontdekt, afwijking ontdekt, vervolgactie uitgevoerd. We hoeven niet op BALLM te wachten om daar te komen. D toont afzonderlijk of BALLM het onderzoek inhoudelijk verrijkt. De hostingproef mag eerder plaatsvinden; een geslaagde FTPS-deploy bewijst geen Python-runtime.

## Praktijktoets en bewijsgrenzen

De eerste [vergelijkende ontwikkelproef](EVALUATION.md) gebruikt vier strategieën met een gelijk maximaal actiebudget op zeven vaste fictieve gevallen en een optionele publieke metadata-proef. De [hostingproef](HOSTING.md) is afzonderlijk uitvoerbaar in een private accountmap. Geen onafhankelijke effectclaim of bevestiging van de Theory7-runtime op basis van CI.

De [historische CISA-casus](https://github.com/E-AI-MODEL/NGBSE20.3/blob/43dc316a3cba133d0a2455ea7c9da16fc132244c/evidence/cases/2026-12-10-cisa-kev-ransomware/README.md) is nuttig omdat de statuswijziging in twee vastgelegde officiële catalogusversies aantoonbaar is. De originele research-JSON en onze commit leggen de vergelijking vast. Het oorspronkelijke tussenliggende downloadbestand en volledige contemporane zoektrace ontbreken. Deze casus bewijst niet dat de huidige zelfstandige software de bron zelf ontdekte, dat NGBSE als eerste was of dat CISA/NCSC eerder niets wist. Gebruik de casus voor replay en regressie, niet als ongeziene effecttest. De nieuwe engine mag de bekende JSON-URL, CVE of statuswijziging niet als voorgeprogrammeerde oplossing krijgen in de open test.

Ontwikkel aanvullende cases in meerdere domeinen, bijvoorbeeld publiek onderzoek naar energie, mobiliteit of wetenschappelijke datasets. Voer naast synthetische regressies echte bronproeven uit. Voor de beslissende proef worden eindbronnen, opvallende velden, exacte wijzigingen en relevante vervolgvragen vooraf aan beoordelaars vastgelegd, maar niet aan de onderzochte engine gegeven. Gebruik een tijdgebonden of bevroren bronwereld om achteraf voorkennis en veranderende webinhoud te beperken. Maak van geobserveerde hiaten in toegankelijke testdata geen veronderstelde uitputtende lijst van alle mogelijke blinde vlekken.

Vergelijk onder gelijk bron-, tijd- en actiebudget:

- één gewone zoek-/retrievalronde;
- een sterke vaste iteratielus zonder gapsturing;
- NGBSE met deterministische regels en dezelfde collectors;
- NGBSE met BALLM, plus een gelijkwaardig modelgestuurd alternatief met dezelfde model- en tooltoegang en vergelijkbaar tokenbudget.

Meet ontdekking van bruikbare eerder niet gegeven bronnen, gevonden en met bewijs onderbouwde afwijkingen, beantwoorde vervolgvragen, daadwerkelijk nieuwe relevante observaties, aantal onjuiste claims, duplicaten, open vragen, kosten, tijd en mislukte/overgeslagen acties. Beoordeel niet het aantal geproduceerde gaps als succesmaat. Gebruik waar zinvol ablaties voor novelty, temporal en BALLM om te bepalen welke toevoeging onder de testvoorwaarden bijdraagt. Leg beoordelingsregels, onbekende uitkomsten en stopcriteria vooraf vast. Laat blind beoordelen waar mogelijk. Bewaar resultaten per case inclusief fouten; beoordeel de kosten en het nut van een extra ronde. Een beter resultaat in een specifieke proef ondersteunt alleen die vergelijking. Pas na zulke metingen kan een bredere effectclaim worden overwogen.

## Afbakening van dit ontwerpbesluit

Deze wijziging beschrijft de productconstructie en volgorde. De baseline wordt niet herschreven, de private code wordt niet gepubliceerd, er wordt geen hostinginstelling of providercredential veranderd en er wordt geen nieuwe runtime geïntroduceerd. De eerstvolgende implementatie is A, gevolgd door B en C. De eerder voorgestelde vaste host-/pad-allowlist voor open ontdekking wordt niet ingevoerd. Voor gecontroleerde bronvergelijkingen blijven expliciete bindingen geldig. Nieuwe repositorywijzigingen worden op geïsoleerde branches getest; merge en uitrol volgen de bestaande beslismomenten.

Zelfreview: het brononderzoek en deze ontwerptekst zijn door dezelfde assistent uitgevoerd, met Superagent, Superagent Techniek en de technische claimreview van EAI Blindspot als werkwijzen. Dit is geen onafhankelijke agentvalidatie of onderwijskundige EAI-classificatie. Ontwerpclaims zijn als toekomstig gedrag geformuleerd. De beslissende tegenproef voor dit ontwerp is of een open vraag werkelijk leidt tot onbekende bron, onbekende afwijking en nieuwe uitgevoerde onderzoekstaak, zonder vooraf gegeven antwoord of domeinspecifieke oplossing. Lukt dat niet, dan is C niet bereikt, ook niet bij volledig groene unit-tests.
