# LIM research alignment: Wikimedia path

[Current assessment](public/CURRENT.md) · [Machine-readable result](public/CURRENT.json)

The current focus and evidence readiness are independent goal contracts. Historical R170/R171 results remain in ../lim-alignment/; the new monitor does not alter them or restart data acquisition.

Reproduce the checked projection from the exact published source blobs:

```sh
git clone --branch v0.7.0 --depth 1 https://github.com/E-AI-MODEL/lim.git /tmp/lim-v070
# Run from this directory, with the research repository and bound commit available locally.
python render.py --lim /tmp/lim-v070 --repo ../../.. --out /tmp/wikimedia-monitor
```

Pass an actual path to the NGBSE repository root (the relative path depends on your working directory). The renderer requires the exact clean LIM release commit; verifies SHA-256 and Git blob identities of the source records; performs real capture/report/verify in isolated fresh ledgers for each goal; then repeats and checks normalized results. No source material is fetched or interpreted by the scorer. The dated reviewed projection in observation.json remains the evidence inputs; an updated review must be separately recorded when evidence changes.
