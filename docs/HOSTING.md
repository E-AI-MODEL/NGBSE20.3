# Bestaande hosting: eerst accountproef

Theory7 vermeldt bij [webhosting](https://www.theory7.net/webhosting/) Python, Node.js, cronjobs en DirectAdmin. De [CloudLinux-pagina](https://www.theory7.net/cloudlinux-hosting/) noemt SSH en cronjobs niet op dezelfde manier bij alle pakketkaarten, terwijl de FAQ en [migratie-informatie](https://www.theory7.net/en/blog/migrating-from-one-com-to-theory7) SSH bij alle pakketten noemen. [Webhosting Mini](https://my.theory7.net/store/webhosting/) noemt 2 CPU-cores, 1 GB RAM, 10 GB opslag en 25 GB dataverkeer. Dit zijn productspecificaties, geen gemeten capaciteiten van ons account. CloudLinux Python Selector kan via Passenger een app op DirectAdmin/LiteSpeed draaien, mits de provider de component beschikbaar heeft gemaakt ([CloudLinux-documentatie](https://docs.cloudlinux.com/cloudlinuxos/cloudlinux_os_components/#python-selector)).

De bestaande eaimodel.nl/ngbse/-publicatie is een afzonderlijk goedgekeurd statisch artifact. FTPS-toegang of werkende PHP betekent niet dat Python, SQLite en workerprocessen in het huidige account beschikbaar zijn. Er is geen toegang tot het daadwerkelijke DirectAdmin-account in deze ontwikkelsessie en er is geen live accountproef uitgevoerd. Verander geen DNS, hostingabonnement, FTP-secret of publieke bestanden.

## Eenmalige, private accountproef

Open MyT7 > Hosting > huidige pakket > DirectAdmin. Controleer of Setup Python App/Python Selector en SSH/Terminal of een eenmalige cronopdracht beschikbaar zijn. Zet de private repository of een gecontroleerde kopie van uitsluitend de benodigde Python-code buiten public_html. Voer vanuit de private checkout uit (pas de paden aan de werkelijke document root aan; controleer die in DirectAdmin):

    PYTHONPATH=. python3 scripts/hosting_probe.py --private-dir "$HOME/.ngbse-probe" --web-root "$HOME/domains/eaimodel.nl/public_html" --live

Het script maakt tijdelijke SQLite-bestanden, controleert private maprechten, processtart en flock, voert een kleine echte publieke HTTPS-zoekactie uit via de bestaande geïsoleerde transportworker en start één tweestaps-engineproef. Maximaal drie publieke requests, geen credentials, geen webserver, geen schedulerwijziging. Tijdelijke testbestanden worden verwijderd. De uitvoer bevat versies, statussen, aantallen en hashes; geen bestandspaden, secrets of broninhoud. Een geslaagde batch_ready betekent alleen dat het account die concrete batch kan uitvoeren. Het test geen web-appkoppeling, TLS voor een gehoste app, persistente worker, toegangscontrole, resourcebelasting of planning. De CI-proef loopt op GitHub Linux, niet op Theory7.

## Voorkeursroute bij geslaagde accountproef

Behoud de publieke preview en de afzonderlijke deployworkflow. Zet code en ledger in een private app-root, niet in de publieke directory. Gebruik een provider-ondersteunde Python-app/WSGI-route voor korte geauthenticeerde aanvragen. Onderzoekstaken moeten via een afzonderlijke begrensde worker of expliciet toegestane cronbatch lopen; de lokale loopback-server uit Studio mag niet direct via een publieke reverse proxy worden aangeboden. Voeg authenticatie, actiegebonden autorisatie, bescherming tegen cross-user toegang, request-/opslaglimieten en een gecontroleerde stopstatus toe voordat een publieke route bestaat. Eerst een eigenaarstest met een vaste niet-vertrouwelijke opdracht. Een goedgekeurde hostproef en publicatiebesluit zijn afzonderlijke stappen. Indien batch of web-runtime niet beschikbaar is, blijft Studio lokaal bruikbaar en de bestaande website statisch; geen automatische aanschaf van een VPS of dienst.

De eerste uitvoering op de GitHub Actions-runner slaagde in [run 48894557170](https://github.com/E-AI-MODEL/NGBSE20.3/actions/runs/48894557170): batch_ready true, private opslag, SQLite, subprocess, lock, daadwerkelijk DataCite-transport en kleine engineproef geslaagd. Dit test de probe en de engine op die runner, niet het Theory7-account. WSGI/app-mapping, planning en publieke authenticatie bleven not_tested.

## Gecombineerd privépakket

De integratiecontrole maakt een beperkte ZIP uit het exacte Git-tree, met de benodigde Python-modules, Studio-assets, een fictieve demo en de hostingproef. Het archief bevat geen repositoryhistorie, journals of credentials en blijft in de private GitHub Actions-artifacts. Zie [README_RUNTIME.md](../README_RUNTIME.md). De controle voert de demo en replay vanuit de uitgepakte ZIP uit en test de runtimeprobe op de runner. Een eigen accounttest blijft nodig; de lokale webserver mag niet publiek aangeboden worden.
