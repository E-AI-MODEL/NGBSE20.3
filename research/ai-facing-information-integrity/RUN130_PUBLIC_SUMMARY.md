# Run 130: local reproduction of summary/body scope

An actual isolated local Sphinx 8.2.3 build of sphinx-llm-friendly 0.7.0 reproduced the previous source-only hypothesis: a synthetic first paragraph excluded from Markdown either by the documented CSS class or the `only:: not llm` directive was still included in the default llms.txt summary. An explicit summary omitted that paragraph; the unexcluded control retained it in both outputs. A correctly matched `excluded-page.rst` document exclusion removed that Markdown file and the index link, while the retained Markdown navigation linked to HTML. The preliminary bare-name pattern did not match; the four initial builds and failed assertion are retained, not counted as confirmation of document exclusion. All four corrected builds replayed exactly. This is controlled local format behavior, not a deployed publisher discrepancy, harmful disclosure or measured AI effect. Pydantic AI's licensed source declares the public index, but current conservative robots qualification failed; only the robots response was requested, not HTML or the AI index.

Source: [sphinx-llm-friendly 0.7.0 release](https://pypi.org/project/sphinx-llm-friendly/0.7.0/), [default summary selector](https://github.com/scrapy/sphinx-llm-friendly/blob/2f5b77c315d5230429761063b475c7c1b015ca79/sphinx_llm_friendly/_llms_txt.py), [body projection](https://github.com/scrapy/sphinx-llm-friendly/blob/2f5b77c315d5230429761063b475c7c1b015ca79/sphinx_llm_friendly/_llm.py), [document exclusion](https://github.com/scrapy/sphinx-llm-friendly/blob/2f5b77c315d5230429761063b475c7c1b015ca79/sphinx_llm_friendly/_exclude.py), MIT. [Pydantic AI documentation source](https://github.com/pydantic/pydantic-ai/blob/b946e40e344b7a2852d98a8ef1e1b1e3771751eb/docs/index.md), MIT. Source qualification is not deployment provenance.

| Inert local configuration | First paragraph in HTML | In Markdown | In default/configured index |
|---|---|---|---|
| Exclusion class | yes | no | yes |
| Presentation-only directive | yes | no | yes |
| Exclusion class with explicit summary | yes | no | no |
| Ordinary paragraph | yes | yes | yes |

96 AI-integrity unittest cases (91 passed, 5 skipped), 13 robots tests; 97 owner measurement members exact re-read. Eight local Sphinx builds: four initial builds with a nonmatching bare filename pattern retained, four corrected exact source-path controls passed and independently replayed (12 marker triplets and 16 output hashes); six installed extension modules exactly match pinned source. No remote model runs.

Cumulative broad 0/100,000; targeted 33 domains / 39 representations; 108 verified observations, 55 candidates, zero formally confirmed findings. Next: due repeat when eligible and independently qualifying new current or lawful archive coverage. Representative usable-content admission remains unproved.
