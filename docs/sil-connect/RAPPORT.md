# SIL Research Engine: onderzoek, audit en verbetering (25 december 2026)

Status: [PR #32](https://github.com/E-AI-MODEL/NGBSE20.3/pull/32) is op 25 december 2026 gemerged. Dit rapport bevat de rectificatie van 25 december over de dot-link-watcher. Zelfreview: de maker van de wijzigingen heeft ze ook getoetst. De conclusies in dit rapport zijn uitleg bij bewijs en zelf geen bewijs.

## 1. Kern

De runs haalden meer op dan ze zeiden. In vier exports stonden vier tegenstrijdigheden die geen enkele conclusie noemde. Eén eerdere correctie van een versiebereik was niet opgehaald, hoewel de lijst met versies wel binnen was. Beide typen vindt de engine nu zelf, zonder regels voor een bepaalde CVE.

- `sil_connect.py` leest bestaande exports van de drie onderzoekslijnen opnieuw, naast elkaar. Het voegt de lijnen niet samen.
- Open vragen worden uitvoerbare taken in `follow-ups.json`. Een volgende run kan die starten.
- Live bevestigd in CI: de engine vond zelf dat het CVE-record eerst 25.0.0 als ondergrens had, en welke bot in de downstream-issue handelde.

**Waar staat welke code?** `nuggets.py`, Signal Trace, Agent Trace en de rapportvorm staan niet in NGBSE20.3 maar in `E-AI-MODEL/finding-and-footnote` (`backend/sil_explorer/`). NGBSE20.3 is de motor daaronder. HEAD van `main` was bij aanvang gelijk aan de referentiecommit `f018f5c`. Alle wijzigingen staan in NGBSE20.3; voor de Explorer ligt alleen een voorstel klaar (`explorer-proposal.patch`).

**Ontbrekend materiaal.** Van run 85248549 is alleen het Markdown-rapport aangeleverd, niet de JSON. Die run is dus niet uit ruwe gegevens heranalyseerd. `nodejs.org/dist/index.json` is niet rechtstreeks gelezen (robots-regel). De tekst van dot-link #651 en #653 kon niet via de webpagina worden gelezen; wel zijn accounts, verwijzingen en machinestatus van #651 via de API in CI vastgelegd.

## 2. Inhoudelijke bevindingen

Herkomst: **bekend** = stond in de opdracht; **engine** = komt nu uit `sil_connect.py` of een live run; **aanvullend** = handmatig onderzoek.

| # | Bevinding | Status | Herkomst |
|---|---|---|---|
| 1 | De eerste versie van het CVE-record (17-12, 18:44:42 UTC) noemde `25.0.0 tot 26.15.1`. Tien minuten later werd dat `26.0.0`. | Bewezen | Aanvullend gevonden, daarna zelfstandig door de engine |
| 2 | Red Hat noemt Node.js 20 in de tekst niet geraakt, maar houdt in de producttabel `nodejs20` op "Will not fix" en `nodejs20-lts` op "Affected" (Hardened Images). | Bewezen tegenspraak; welke kant klopt is onbekend | Richting bekend, invulling engine |
| 3 | Red Hat houdt `nodejs25` op "Will not fix", terwijl de tekst die lijn niet noemt. Dat past bij de ingetrokken ondergrens uit 1. | Kandidaat; verband niet aangetoond | Engine (vraag), aanvullend (verband) |
| 4 | Node.js noemt ook 27.0.0-alpha tot en met alpha.0.3.0 geraakt. Het bereik in CVE Program, GitHub, OSV en EUVD stopt bij 26.15.1. | Bewezen verschil tussen brontekst en gestructureerde kopieën | Aanvullend. De engine meldt alleen dat de pagina ongelezen bleef |
| 5 | Red Hat noemt een reverse proxy als blokkade van het aangetoonde RCE-pad. Node.js waarschuwt daarbij dat andere aanvalswegen kunnen bestaan en dat upgraden de enige oplossing is. Red Hat noemt dat voorbehoud niet. | Bewezen verschil in tekst; kandidaat voor betekenisverlies | Aanvullend |
| 6 | Het CISA-oordeel in het record bleef "Exploitation: none" (17-12), terwijl hetzelfde record op 18-12 een verwijzing kreeg naar een repository met de naam van deze CVE. | Kandidaat; inhoud van die repository niet gelezen | Aanvullend, uit vastgelegde versies |
| 7 | De export meldt dat bronnen het eens zijn over de ernst. In dezelfde export staan critical, Important en medium. | Bewezen | Engine |
| 8 | Agent Trace zegt "No agent is named", terwijl de credits Claude noemen. | Bewezen | Richting bekend, invulling engine |
| 9 | Bij CVE-2026-134923 noemt Red Hats eigen API 4 van de 14 bulletins die CVE-record, GitHub en EUVD noemen. | Kandidaat; kan op verversing wachten | Engine |
| 10 | De "golden nugget" bij CVE-2026-159123 is één van drie gelijke gevallen. De Openwall-links bij 159123, 159125 en 159126 kwamen binnen 2,8 seconden in de records. | Eén reeks bewezen; automatische oorzaak waarschijnlijk, niet genoemd in deze records | Aanvullend |

**Positieve controles.** Het versiebereik van CVE-2026-143945 is gelijk bij CVE Program, GitHub, OSV en EUVD. De CVSS-basis van CVE-2026-134923 is gelijk bij Red Hat, GitHub en EUVD.

**Legitiem verschil.** Red Hat geeft AC:H en 8.1 waar anderen AC:L en 9.8 geven. Red Hat licht dat zelf toe. Dat is een eigen beoordeling, geen informatieverlies. Ubuntu geeft medium zonder score of reden, met status needs-triage; dat blijft een vraag.

**SUSE.** Revisie 1 zette de ernst op critical voordat er scores waren; die volgden in revisie 2. De 20 aanbevolen pakketten en de 332 niet-geraakte pakketten overlappen niet. Geen aanwijzing voor verlies.

## 3. Referentiecasus: de keten bij dot-link

| Schakel | Vastgelegd | Bron |
|---|---|---|
| Publicatie | Node.js noemt 26.15.1 als oplossing voor een kritieke kwetsbaarheid | Node.js-tekst |
| Signaal valt weg | De changelog van 26.15.1 mist de zin "This is a security release."; bij 26.15.0 staat die wel. De indexer van Node.js zoekt precies die zin | `CHANGELOG_V26.md`, `nodejs-dist-indexer/src/is-security-release.js` |
| Verwerking | De watcher vertrouwt alleen `row.security === true` | `check-pinned-runtimes.mjs`, `nodeStatus` |
| Opgeslagen toestand | `node: latest v26.15.1, security: false` in Base64 | Issue #651 |
| Volgende actor | `dotsweeper[bot]` reageert op 21-12, 10:36 UTC | Live run |
| Vervolg | De eigenaar verwijst op 25-12 naar #652. De commits noemen Claude Code | Live run, git |
| Resultaat | De runtime-update is op 25-12 om 03:00 UTC gemerged. Die wijzigt `check-pinned-runtimes.mjs` niet. | [dot-link PR #652](https://github.com/YusukeIt0/dot-link/pull/652) |
| Reparatie | #654 is op 25-12 om 03:23 UTC gemerged en wijzigt de detectie wel. De watcher raadpleegt ook de officiële Node.js-beveiligingsberichten. Bij een onleesbare bron wordt de beveiligingsstatus onbekend in plaats van negatief, tenzij een ander signaal de update al bevestigt. De PR sluit #653 en noemt Claude Code. | [dot-link PR #654](https://github.com/YusukeIt0/dot-link/pull/654), [mergecommit](https://github.com/YusukeIt0/dot-link/commit/02755205946b0744320784b0eeef5752894980e0) |

Tegenbewijs en nuance:

- De misser verhinderde de review niet: `outdated: true` was genoeg om die te starten.
- **Rectificatie, 25-12:** de eerste versie van dit rapport behandelde #652, maar miste de al gemergde [reparatie #654](https://github.com/YusukeIt0/dot-link/pull/654). De wijziging in de broncode is gecontroleerd; de PR beschrijft ook een geslaagde test voor deze specifieke Node.js-casus. Die test is niet onafhankelijk herhaald. De historische misser blijft een bevinding; de reparatie betekent niet dat alle toekomstige gevallen zijn afgedekt.
- Dat dotsweeper de onjuiste classificatie zelf benoemde, is hier niet bevestigd: de tekst van die reactie is niet gelezen. De PR-tekst benoemt de misser wel.
- Dat de ontbrekende zin de indexvlag veroorzaakt, volgt uit code en changelog. De index zelf is niet gelezen.
- Een credit voor Claude bewijst een toeschrijving, niet welke handeling is verricht.

**Welke lijn ziet wat?** Signal Trace ziet de status en de tegenspraak. Agent Trace ziet de credit en telt zes versies van het record. Pas samen blijkt dat vijf versies van het bereik niet in de exports staan, en dat leidt tot bevinding 1. Discovery vond de Openwall-toevoeging; Agent Trace kent bij dezelfde partij het programma ADPogram, maar in een ander record. Dat blijft daarom een aanwijzing.

## 4. Waar de engine informatie verloor

| Soort verlies | Oorzaak in code | Gevolg | Wijziging |
|---|---|---|---|
| Nooit opgehaald | `sil_sources.py`, `cve_history(max_versions=2)` | Correctie van 25.0.0 onzichtbaar | Leest ook de eerste versie; bij verschil ook de tussenliggende |
| Opgehaald, niet opgeslagen | `cve5_fields` liet `defaultStatus` weg | "Affected" en "unaffected" zonder versies zagen er gelijk uit | Nieuw veld `cna_default_status` |
| Opgehaald, niet opgeslagen | `cve5_fields` bewaarde van SSVC alleen naam en datum | Oordeel van CISA verdween | Nieuw veld `adp_ssvc` |
| Opgehaald, niet opgeslagen | `Routes.issue` gooide auteur, app en status weg | Agent niet te volgen | Auteur en machinestatus worden observaties |
| Opgeslagen, niet geïnterpreteerd | Base64 alleen op vorm herkend | `security: false` bleef "niet getest" | `machine_states`: strikt decoderen als data, nooit uitvoeren |
| Geïnterpreteerd, niet verbonden | Explorer: `external_sources.collect` draait na het vergelijken, in `finalize` | Red Hat, SUSE, Ubuntu en EUVD grotendeels niet vergeleken | `sil_connect.py` |
| Vraag zonder taak | `_tasks_for`: een relatie kreeg alleen een taak als het record zelf was gewijzigd | Twintig vragen zonder stap | Route `thread`; zie hieronder |
| Hele run verloren | `_linked_records`: een `http://`-link gaf een crash | Geen rapport. Dezelfde fout zit in `main` | Link wordt overgeslagen en gemeld |
| Hele run verloren | `process_hits`: geen budgetcontrole per commit | Geen rapport. Dezelfde fout zit in `main` | Controle toegevoegd |
| Vals groen | CI: `sil_verify.py \| tee` verborg de foutcode | Afgekeurde run leek goedgekeurd | `set -o pipefail` |

**De twintig vragen.** Het probleem zat in de taakdefinitie, niet in budget of bronadapter. Voor issues was de volgende stap technisch mogelijk: de reacties lezen. In run 4c639e84 gaan veel relaties terug op één lijst-issue met ruim dertig advisories. Zo'n issue wordt nu één keer gelezen; de overige vragen krijgen de reden `same_source`. Vermeldingen in commits, zoals in het Discovery-rapport, houden dezelfde grens als voorheen.

**Agent Tracing.** De patroonherkenning in `agent_record.py` accepteerde "with Claude" alleen aan het zinseinde of voor leesteken. "Claude and Anthropic Research" viel erbuiten. `sil_connect.py` onderscheidt persoon, organisatie, programma, workflow, AI-model, AI-agent en onbekend. Een losse naam blijft onbekend; ook een GitHub-account van het type User bewijst geen persoon. "Persoon" wordt daarom nu nooit automatisch toegekend.

**Hervatten.** De export bevat waarden, hashes en adressen, maar niet de vastgelegde bestanden, het journal of het issue achter iedere open vraag. Heranalyse kan; een run exact voortzetten vanuit alleen de export kan niet. `follow-ups.json` vult het deel "wat nu" aan.

## 5. Oud en nieuw

| Meting | Oud (`f018f5c`) | Nieuw |
|---|---|---|
| Tegenstrijdigheden uit de vier exports benoemd | 0 | 4 |
| Legitieme verschillen als verlies aangemerkt | 0 | 0 |
| Uitvoerbare vervolgtaken uit de exports | 0 | 2, beide live uitgevoerd |
| Bereik van CVE-2026-143945 in de tijd | 1 waarde in de exports | 2 waarden, correctie gedateerd |
| Vragen van dit type zonder taak in de testwereld | 6 van 23 | 5 van 23, waarvan 2 met dezelfde bron en 1 door budget |
| Requests in dezelfde testwereld | 78 | 82 |
| Kosten van de live vervolgrun | n.v.t. | 15 requests, 16 seconden, geen modelaanroepen |

De testwereld is synthetisch en klein. De telling van vragen verschuift daar weinig; de winst zit vooral in de reden die iedere vraag krijgt. Er is geen gelijktijdige live vergelijking tussen oud en nieuw gedaan.

## 6. Tests en runs

| Wat | Commit | Uitkomst |
|---|---|---|
| Baseline NGBSE | `f018f5c` | 429 tests, 1 overgeslagen, geslaagd |
| NGBSE nu | `61a8305` | 459 tests, 1 overgeslagen, geslaagd |
| Explorer, ongewijzigd, op deze motor | `e6e5fb3` met `61a8305` | 294 tests geslaagd |
| Explorer met het voorstel (Python) | lokaal | 294 tests geslaagd. De TypeScript-regel is niet getest |
| Live vervolgrun | `61a8305`, CI 51716151667 | Geverifieerd; bevinding 1 herrekend uit de vastgelegde bytes |
| Live pilot, volledig | `eeb3080`, CI 51713184316 | 18 bevindingen, 10 kandidaten, 189 requests. **Afgekeurd**: 27 van 30 herrekend, door mijn nieuwe veld |
| Zelfde bytes, verbeterde verifier | `61a8305` | 30 van 30 herrekend. Het oude rapport wijkt af, omdat daar de foutmelding nog in staat |
| Live pilot daarna | `61a8305`, CI 51716151667 | Geverifieerd, maar mager: GitHub weigerde 44 verzoeken. 0 bevindingen |

De 18 en 10 tellen geen verlies, alleen waargenomen verschillen. In de volledige pilot kwam geen thread aan de beurt; daarna heeft één thread per ronde voorrang gekregen. Dat laatste is met fixtures getoetst en nog niet in een volledige live run gezien.

Tegencontroles in `tests/test_sil_connect.py`: correcte overdracht, verschil met eigen toelichting, ontbrekende bron, ander product of andere versie, betekenisloze status, geen strikte Base64, dubbele run, gewone workflow, voornaam Claude of Jules, en een takenbestand met ongeldige doelen.

## 7. Grenzen

- Bevinding 4 vindt de engine niet zelf. Daarvoor moet hij tekst van makers mogen lezen, en die sites staan niet op de lijst van toegestane bronnen.
- Discovery geeft nog niets automatisch door. De koppeling loopt via exports en het takenbestand.
- Decision en action worden alleen genoemd als een bron ze vastlegt. De tabel in deel 3 is deels met de hand gelegd.
- De app gebruikt deze wijzigingen pas als de vastgezette commit in de Explorer wordt opgehoogd. De nieuwe reactieroute vraagt daar ook één extra toegestaan adres.
- Of dit bij veel andere CVE's meer relevante informatie oplevert, is nog niet gemeten. Volgens het eindcriterium is de opdracht daarmee deels voltooid: het vermogen is aangetoond op deze casussen, niet in de breedte.

## 8. Verbeterplan

1. PR #32 is gemerged. Beoordeel het afzonderlijke Explorer-voorstel.
2. Volledige live pilot zodra GitHub weer ruimte geeft, om de threadroute in de breedte te zien.
3. Besluit over tekst van makers: welke sites mogen op de lijst? Dat dekt bevinding 4.
4. In de Explorer: externe bronnen ophalen vóór het vergelijken, en de samenvatting van de ernst op alle vastgelegde waarden baseren.
5. Vooraf vastgelegde meting op CVE's die niet voor de ontwikkeling zijn gebruikt.

## Zelf uitvoeren

    python experiments/sil-reproduction/sil_connect.py export1.json export2.json agent-trace.json --out out/reading
    python experiments/sil-reproduction/sil_pipeline.py run --follow-ups out/reading/follow-ups.json --only-follow-ups --rounds 2 --previous none
