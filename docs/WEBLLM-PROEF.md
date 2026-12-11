# WebLLM-proef: Qwen 2.5 op de cloudcomputer

De proef vergelijkt drie varianten op dezelfde zes opdrachten uit onderwijs, openbaar vervoer en energie. Elke taak krijgt een echte aanvraag uit de Evidence Ledger. De browser leest alleen lokale, vooraf gecontroleerde modelbestanden. Het Ledger controleert het antwoord daarna opnieuw. De drie voorbeelden zijn fictief; er worden geen echte personen, systemen of bronnen onderzocht.

## Voorcontrole

- Geteste implementatie: commit `764098abb2dcc9230b8e2c69b4c2690f1341188a`; WebLLM 0.2.89. De proef voegt meetcode toe, maar wijzigt de bestaande browserclient, worker en validatie niet.
- 5 browsertests met een vervangen model en 12 Python-tests op de bestaande modeluitwisseling zijn groen. Dit zijn geen metingen van modelkwaliteit.
- Cloud Chromium 158.0.8127.0: zonder software-instellingen was er geen WebGPU-adapter. De SwiftShader-adapter kon wel daadwerkelijk een WebGPU-rekenopdracht uitvoeren (13 × 17 = 221). Die adapter draait op de CPU en heeft geen `shader-f16`. Gebruik voor alle drie de modellen dezelfde `q4f32_1`-variant.
- De gewichten en WASM-bibliotheken zijn lokaal opgeslagen; exacte revisies, lengtes en SHA-256 staan in [de drie manifesten](../browser/probe/manifests/). De eerste twee lege laadpogingen door een fout in de lokale assetroute tellen niet mee. Na herstel laadde Qwen 0.5B vanuit een nieuwe browseropslag; dat op zichzelf is nog geen voltooid modelantwoord.

Zie [de instructies om de proef te herhalen](../browser/probe/README.md). 

## Volledige uitkomst op deze cloudcomputer

| Qwen 2.5, q4f32_1 | Laden uit lokale bestanden | Piek browser-PSS | Eerste opdracht | Geldige JSON / beoordeling |
| --- | ---: | ---: | --- | --- |
| 0.5B | 2,128 s | 2.959 MiB | Device verloren na 596,349 s. Vijf vervolgaanroepen op die worker faalden direct. | Geen |
| 1.5B | 6,763 s | 2.512 MiB | Na 600 s afgebroken zonder volledig antwoord. Overige vijf opdrachten niet gestart. | Geen |
| 3B | Niet voltooid | 2.928 MiB | Device verloren tijdens laden, laatste melding 92,6%. Geen opdrachten gestart. | Geen |

De drie proeven draaiden opeenvolgend, elk met een schone browseropslag. PSS is het bemonsterde procesgeheugen van Chromium en zijn subprocessen, niet GPU-geheugen. Het getal van 0.5B is inclusief de fase waarin de device uitviel; dat maakt het geen maat voor de benodigde modelgrootte. Geen werkende hardware-adapter, geen betrouwbare tokens per seconde en geen oordeel over welk model beter redeneert. Laadtijden zijn lokale laadtijden, geen internetdownload. De browser vroeg 290.845.588, 881.809.552 en 1.749.684.424 bytes aan modelbestanden op loopback; deze tellers zijn geen bewijs dat elke aanvraag volledig werd geleverd. Nul modelverzoeken vóór de startknop en nul geblokkeerde of niet-toegestane verzoeken in alle drie eindruns.

De Ledger bevat zes echte foutreceipts van 0.5B. De twaalf open aanvragen voor 1.5B en 3B zijn daarna lokaal geannuleerd; die annuleringen zijn geen antwoorden van het model. In de achttien journaals zijn geen voorstellen, bewijslinks of observaties bijgekomen en is de testclaim onveranderd gebleven. Dat toont het foutpad met een echte browserstoring. Het bewijst niet dat de succesvol verwerkte JSON van deze modellen van voldoende kwaliteit zou zijn. De bestaande 5 browserstubs en 12 Ledgertests blijven apart.

### Controle buiten de vergelijking: één token

Dezelfde 0.5B-gewichten en worker, in een nieuw profiel, kregen één korte gebruikerszin en een limiet van één token, zonder JSON-schema. Lokaal laden lukte in 2,906 s (piek 1.997 MiB PSS); na 90 s was er nog geen modelantwoord. Deze controle kreeg geen Ledger-aanvraag. Zelfs zonder JSON-schema levert deze cloudroute in de gemeten termijn dus geen antwoord. Dat is geen bewijs voor een specifieke oorzaak van de uitval.

**Besluit:** op deze cloudcomputer niet kiezen tussen de drie modellen op basis van kwaliteit of snelheid. De browserroute heeft geen werkende end-to-end inferentie aangetoond. De foutafhandeling in het Ledger werkte wel voor de ontvangen fouten. De proef blijft in concept-PR #1; er is niets gemerged of gepubliceerd.
