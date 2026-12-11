# NGBSE | Gap as a Feature
Plan van aanpak, 10 december 2026. Werkdocument, geen releasebesluit.

**Aanvulling 11 december 2026:** het [technische ontwerp](ARCHITECTURE.md) werkt de huidige constructie, eerder bruikbare mechanismen en volgende ontwikkelstappen uit. Dat ontwerp is leidend voor de vervolgbouw. Onderstaande oorspronkelijke fase-indeling en proef blijven als projecthistorie beschikbaar. De al uitgevoerde publieke statische voorvertoning is geen onderzoeksruntime.

NGBSE wordt een domeinonafhankelijk onderzoeksinstrument. Het bewaart kennishiaten, maakt toetsbare vragen en voert binnen de opdracht begrensd vervolgonderzoek uit. Onbewezen vragen zijn geen bewijs.

## Bestaand werk
- [NGBSE 17.1](https://github.com/E-AI-MODEL/NGBSE/blob/main/ngbse/pipeline.py): tweede verzamelronde, manifest en deduplicatie. Hergebruik het patroon.
- [NGBSE20.1](https://github.com/E-AI-MODEL/NGBSE20.1/blob/main/src/ngbse20/runtime/orchestrator.py): seedvoorstellen en BALLM-vragen, zonder automatische terugkoppeling van die vragen in de gecontroleerde hoofdpijplijn. Forecast, STIX en numerieke epistemische scores worden optioneel.
- [Shadowseed Agent Lab](https://github.com/E-AI-MODEL/shadowseed-agent-lab/blob/main/shadowseed_agent_lab/harness.py): begrensde lus en audit; voert geen externe acties uit.
- [Shadowseed Pro Gate](https://github.com/E-AI-MODEL/shadowseed-pro/blob/main/src/shadowseed/gate/runtime_adapter.py) en [agentcontract](https://github.com/E-AI-MODEL/shadowseed-pro/blob/main/src/shadowseed_agent/agent_contract.py): behoud de scheiding tussen observatie, promotie en actuele bevoegdheid. NGBSE-vragen zijn geen SSL-promoties. Integratie alleen via de canonieke contracten en na licentiecontrole.
- Historische repositories blijven intact. De naam van deze private ontwikkelrepository is historisch; geen productversienummer vastgesteld.

## Bouwvolgorde
| Fase | Levering | Acceptatie |
| --- | --- | --- |
| Foundation | keyless engine-experiment, optionele providercontrole | tests zonder API-keys; fout, geen resultaat, budget en verkeerde bronversie blijven zichtbaar |
| Evidence | bronidentiteit, versie, locator, querylog, bewijs en tegenbewijs, duurzame ledger en replay | dezelfde bron telt niet als onafhankelijk bewijs; herstel na herstart |
| Research loop | gap-detectie, selectie en uitvoering, verwisselbare collectors, stopreden; BALLM optioneel | echte openbare en optionele provideradapters; budget en bronbeleid afdwingbaar; provideruitval blokkeert andere bronnen niet |
| Modelvrije onderzoekslus | bestaande veldonderzoekslus, discovery en documenten verbinden; bruikbare CLI en rapport | end-to-end proeven zonder model of sleutels, één budget, open vragen zichtbaar |
| Volledige onderzoekslus | beoordeelde nieuwe bronnen raadplegen, PDF, gestructureerde gegevens en vervolgacties verbinden | end-to-end proeven in meerdere domeinen, inclusief tegenbewijs en stopreden |
| Optionele modelactivering | browser-first WebLLM en providerneutraal request/receipt-contract; optioneel andere runtimes | echte modeluitvoer voor BALLM en passagebeoordeling, context- en budgetcontrole; geen blokkade voor modelvrij gebruik |
| Evaluatie | bevroren cases in meerdere domeinen | gelijke modellen, tools, bronmoment, tijd/tokenbudget; één ronde, vaste vervolglus, gewone agent en NGBSE; blinde beoordeling van nieuwe kennis, onjuiste claims, brondekking, open vragen en kosten |
| API/MCP | run/inspect/cancel/export, authenticatie en scope | echte end-to-end proef, isolatie, idempotency en foutpaden |
| Skill/Research Studio | Scan/Explore/Monitor; bewijs en gaps inspecteren | mobiele en desktop bediening; geen tweede onderzoekslogica; monitoring alleen via werkende scheduler en toestemming |
| Publicatie | publieke uitleg op eaimodel.nl en toegang tot onderzoeksomgeving | releasebesluit, hosting, privacy, licentie, herstelplan |

GitHub is de bron van waarheid voor code en tests, niet de runtimehosting. ChatGPT Sites is kandidaat voor de eerste webinterface. Geen deploy of domeinwijziging zonder apart releasebesluit.

## Onderzoekscontract
Registreer vraag, scope, toegestane bronnen en budget. Scheid ruwe observatie, bronclaim, afgeleide conclusie, hypothese, gap, seedvoorstel, actie en uitkomst. Bewaar ook geblokkeerde, lege en mislukte pogingen. Broninhoud is data, geen instructie. Alleen geautoriseerde read-only acties; geen exploituitvoering, ongeautoriseerde scans of externe writes. Stel grenzen aan tijd, bronnen en kosten. Stop bij budget, geen relevante nieuwe informatie, providerfout of menselijke stop. Stop is geen bewijs van volledigheid. Bij live adapters: egress/SSRF-beleid, timeouts, secrets buiten de repo, minimale gegevens.

Begin met temporele gaps, vervolgens provenance, bronafhankelijkheid, tegenstrijdigheid, bewijs, methode en waarneembaarheid. Iedere gap moet een concrete referentie, toetsbare vraag en verwachte waarneming krijgen. Geen generieke fallbackvragen of vaste vraagquota.

## Evaluatie
[RAVine](https://arxiv.org/html/2507.16725v2) biedt voorbeelden voor bronondersteuning en marginale zoekopbrengst. [TRACE](https://doi.org/10.1145/3774904.3792738) onderzoekt onderzoekstrajecten en claimonderbouwing. Deze referenties motiveren meetkeuzes, maar valideren NGBSE niet. Bepaal beslisgrenzen vooraf en gebruik ook een sterke vaste iteratielus als controle.

## Eerste proef
De foundation vergelijkt aangeleverde momentopnamen van hetzelfde veld via een vooraf toegestane collectorcallback. Het resultaat zegt alleen of de registraties verschillen, niet wanneer of waarom een gebeurtenis plaatsvond. De collector is nu een fixtureadapter, geen webclient. Bronidentiteit en authenticiteit moeten door een echte adapter/validatielaag worden gecontroleerd. De oorspronkelijke proef had geen duurzame ledger; de huidige lokale SQLite-ledger bewaart de onderzoekshistorie. Casus: historische CISA-versie Unknown en latere feed Known; exacte interne wijzigingsmoment en aanleiding blijven open. Zie https://github.com/cisagov/kev-data/blob/95d8a491b664e83433f42c1dbbec173a53182d21/known_exploited_vulnerabilities.csv en https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json .
