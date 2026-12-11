# Model-free research

NGBSE can run structured field research and document research in one journal without a model, Node, WebGPU or API keys. BALLM and the browser exchange stay optional. This is a working bounded path, not a claim that arbitrary questions can be solved without a model.

From the repository root, using Python 3.10+ and an unused journal filename:

    python -m ngbse.core run examples/core/research.json demo.sqlite
    python -m ngbse.core inspect demo.sqlite

The demo is synthetic. It compares two dated estimates and reads a method note, retains the exact observations and passages, records the fulfilled two-version expectation, and leaves a new temporal-change question open. A report contains both historical gaps and current rule signals. A structural expectation is fulfilled in the records only; the engine does not infer a cause or authenticate the source. It does not generate a prose answer.

The CLI takes a trusted JSON configuration with question, scope, policy, documents, snapshots and expectations. See the example. All file paths are selected by the operator, relative to the config or explicitly absolute. The default CLI makes no network calls. Add --datacite only to allow sending the original question to the public DataCite index. Unknown hits remain candidates, not new file paths or automatically fetched documents. A Python caller can use the existing reviewed public field and document collectors directly. No model is necessary for any of these operations.

The orchestrator accepts field_bindings, field_expectations and a trusted field_collector together. Field bindings and document bindings have distinct IDs and references. The ledger freezes the allowed field sources and expectations at the start; the existing Research Loop runs inside the active round and enforces the same combined action ceiling as discovery and document reads. It re-plans after each observation. The field engine is not duplicated. When budget permits, one action is reserved for configured discovery and one for a direct document; explicit field requirements get the first opportunity. An unavailable source can lead to another allowed field lookup. The next newly found temporal or semantic question does not automatically become an executable lookup. Field expectations still come from the caller, not from understanding free text.

This increment does not remove or change the model adapter. The browser test recorded in WEBLLM-PROEF.md did not complete inference; it is not a dependency for model-free research. Unstructured semantic gap discovery, dynamic source admission, native PDF parsing, orchestration recovery, and a general answer synthesizer remain open. No benchmark or comparative effectiveness result is claimed.

An opt-in [core-probe] push runs actual USGS catalog metadata and documentation retrieval in a single model-free invocation. Offline tests exercise a two-version expectation, a second synthetic domain, mixed budgets, failed sources, scope and interruption, and real CLI invocation with local files. The full journal remains inspectable after the CLI exits.
