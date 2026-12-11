# NGBSE Research Studio | privé-installatie

Dit pakket bevat de bestaande Python-engine en de lokale Studio, geen complete Git-repository. Het bevat geen onderzoeksjournals, modelgewichten, inloggegevens of historische bewijsbestanden. Bewaar het pakket privé. Gebruik het niet als openbare webmap.

## Op je Mac (of Linux)

Pak ngbse-runtime.zip uit. Open een terminal in de map ngbse-runtime en voer uit:

    python3 -m ngbse.studio

Gebruik Python 3.10 of hoger. Open de volledige lokale URL uit de terminal. Kies een openbare onderzoeksvraag, een zoekindex en een actiebudget. Je kunt BALLM uit laten. De resultaten staan in een privémap op je computer. De lokale Studio luistert alleen op 127.0.0.1. Stop met Ctrl+C; de bestaande worker rondt een lopende actie af. Niet via een openbare proxy of LAN aanbieden.

Een kleine volledig offline demonstratie:

    python3 -m ngbse.core run examples/core/research.json demo.sqlite
    python3 -m ngbse.core inspect demo.sqlite

Kies een nieuw journalbestand bij elke nieuwe run.

## Theory7: test het bestaande pakket, nog geen webapp

Open MyT7 en vervolgens DirectAdmin voor het eigen hostingpakket. Controleer of een Python-interpreter en een terminal beschikbaar zijn. Pak het archief uit in een privémappad in je account (bijvoorbeeld $HOME/ngbse-runtime), buiten alle publieke document roots. Zet de maprechten op 0700. Controleer het werkelijke publieke pad in DirectAdmin voordat je de opdracht uitvoert.

    cd "$HOME/ngbse-runtime"
    PYTHONPATH=. python3 scripts/hosting_probe.py --private-dir "$HOME/.ngbse-probe" --web-root "$HOME/domains/eaimodel.nl/public_html" --live

Pas --web-root aan wanneer DirectAdmin een ander publiek pad toont. De proef doet maximaal drie openbare DataCite-requests en controleert SQLite, opslagrechten, subprocessen, lock en de eigen engine. Geen installatie, nieuwe dienst, wachtwoord, publieke route of blijvende worker. Het JSON-resultaat geeft de werkelijk gemeten status. Deel alleen die uitvoer; geen wachtwoorden, FTP-sleutels of configuratiebestanden.

batch_ready=true bevestigt dat de concrete batch werkt. Het zegt nog niets over de publieke web-appkoppeling, authenticatie, planning of hostbelasting. Draai ngbse.studio niet als publieke hostingapp. Zie docs/HOSTING.md en docs/STUDIO.md.

## Controle van het pakket

De bijbehorende source-commit.txt en source-tree.txt identificeren de bronversie. SHA256SUMS geeft de hash van ngbse-runtime.zip. Het CI-pakket is uit het vastgelegde Git-tree gemaakt en in een afzonderlijke tijdelijke map uitgepakt voor een offline replay, Studio-import en runtimeprobe op de CI-runner. Het resultaat runtime-receipt.json betreft die runner, niet het Theory7-account. Het archief wordt uitsluitend in de private repository aangeboden.
