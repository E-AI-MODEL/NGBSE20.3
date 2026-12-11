# WebLLM-proef: Qwen 2.5 op de cloudcomputer

De proef vergelijkt drie varianten op dezelfde zes opdrachten uit onderwijs, openbaar vervoer en energie. Elke taak krijgt een echte aanvraag uit de Evidence Ledger. De browser leest alleen lokale, vooraf gecontroleerde modelbestanden. Het Ledger controleert het antwoord daarna opnieuw. De drie voorbeelden zijn fictief; er worden geen echte personen, systemen of bronnen onderzocht.

## Voorcontrole

- Geteste implementatie: commit `764098abb2dcc9230b8e2c69b4c2690f1341188a`; WebLLM 0.2.89. De proef voegt meetcode toe, maar wijzigt de bestaande browserclient, worker en validatie niet.
- 5 browsertests met een vervangen model en 12 Python-tests op de bestaande modeluitwisseling zijn groen. Dit zijn geen metingen van modelkwaliteit.
- Cloud Chromium 158.0.8127.0: zonder software-instellingen was er geen WebGPU-adapter. De SwiftShader-adapter kon wel daadwerkelijk een WebGPU-rekenopdracht uitvoeren (13 × 17 = 221). Die adapter draait op de CPU en heeft geen `shader-f16`. Gebruik voor alle drie de modellen dezelfde `q4f32_1`-variant.
- De gewichten en WASM-bibliotheken zijn lokaal opgeslagen; exacte revisies, lengtes en SHA-256 staan in [de drie manifesten](../browser/probe/manifests/). De eerste twee lege laadpogingen door een fout in de lokale assetroute tellen niet mee. Na herstel laadde Qwen 0.5B vanuit een nieuwe browseropslag; dat op zichzelf is nog geen voltooid modelantwoord.

Zie [de instructies om de proef te herhalen](../browser/probe/README.md). De meetresultaten voor inferentie en beoordeling worden apart toegevoegd. Geen hardwareclaims, merge of publicatie.

## Eerste voltooide cloudmeting

| Model | Adapter | Laden vanaf loopback | Piek browser-PSS | Browserantwoorden | Ledger |
| --- | --- | ---: | ---: | --- | --- |
| Qwen 2.5 0.5B | SwiftShader (software) | 2,128 s | 2.959 MiB | 0/6 met JSON | 6 fouten, 0 voorstellen of bewijslinks |

Het eerste verzoek bereikte na 596,349 seconden geen volledig antwoord: Chromium verloor de WebGPU-device. De vijf resterende verzoeken op diezelfde worker gaven binnen 22 ms een fout terug. Dat zijn geen vijf onafhankelijke mislukte inferenties. De browser logde geen specifieke oorzaak voor de device-uitval; de PSS-meting is geen bewijs dat een geheugenlimiet de oorzaak was. Er waren nul modelverzoeken vóór de startknop en geen verzoeken buiten de toegestane loopbackroute. De zes echte foutreceipts zijn één keer door de bestaande Ledger verwerkt. Er is nog geen grond voor een vergelijking van modelsnelheid, JSON-kwaliteit of inhoudelijke prestaties. De grotere modellen moeten apart op nieuwe browserprofielen worden gemeten.
