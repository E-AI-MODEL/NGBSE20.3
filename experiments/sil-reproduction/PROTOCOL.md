# Reproduction protocol (author-side)
Status label: reproduced, author-side. Not independent replication.
Inputs: preserved cisagov/kev-data snapshots listed in kev-reproduce.py; EPSS fixtures, parser/evaluator and three consumer variants from the dossier package.
Commands: python3 kev-reproduce.py
Success: 15 Dec transition shows 2 additions and 2 ransomware revisions; 18 Dec shows 10 additions, 2 removals; hashes printed per snapshot.
Failure: any transition output differing from the dossier claims, or a snapshot hash mismatch on rerun.
Environment: Python 3, standard library only. Retrieval time and timezone printed by the script.
