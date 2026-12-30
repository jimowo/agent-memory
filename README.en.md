<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>

<p align="center">
  <img src="docs/assets/memo-field.svg" width="860" alt="memo-field · 记忆场">
</p>

<h1 align="center">Long-term memory for local AI agents</h1>

<p align="center"><a href="#quickstart">Quickstart</a> &nbsp;·&nbsp; <a href="#qa">Memory QA</a> &nbsp;·&nbsp; <a href="#benchmarks">Benchmarks</a> &nbsp;·&nbsp; <a href="ROADMAP.md">Roadmap</a> &nbsp;·&nbsp; <a href="https://gitcode.com/qq_37917228/memo-field/releases">Download v1.0</a></p>

<p align="center">
  <code>Python 3.11+</code>　<code>SQLite + FTS5</code>　<code>CLI</code>　<code>MCP</code>
</p>

**memo-field** stores conversations and project decisions in a local SQLite database. In a later session, an agent can retrieve the original text, check the current configuration or look up the version used for a previous deployment.

## What's new

**[v1.1.0-rc.1 · Offline evidence diagnostics](docs/evidence110.md)** adds `evidence_features` and `python -m memo_field evidence -`. The [case table](benchmarks/results/evidence110/cases.csv) covers 1,940 questions, including 142 BEAM and 79 LoCoMo opportunities, plus regressions. The analysis holds out entire conversations and reports bounds for ungraded intermediate answers. Scoring, default retrieval and the MCP tools are unchanged.

**[v1.0.1-rc.1 · Optional evidence review](docs/consistency101.md)**　`Field.ask(question, audit=3)` improved BEAM from 40.75% to 43.50%, below Graph at 45.75%. LongMemEval-S fell from 94.0% to 92.6%, so review remains off by default. The stable benchmark tables below still describe v1.0.0.

**[v1.0.0 · Local memory service](docs/v100.md)** All 12 combinations of Windows, Linux and macOS with Python 3.11–3.14 passed. This release fixes version collisions on low-resolution clocks and includes offline mode, verified SQLite snapshots and 16 MCP tools.

```bash
python -m pip install ./memo_field-1.0.0-py3-none-any.whl
```

```bash
python -m memo_field --offline --db project.sqlite mcp
python -m memo_field.snapshot backup project.sqlite project-backup.sqlite
```

Snapshots contain all users and spaces. Save the printed SHA-256 digest separately. Restore to a new file with `python -m memo_field.snapshot restore project-backup.sqlite restored.sqlite --sha256 DIGEST`. Offline mode blocks model QA and uses Graph for enriched retrieval.

## Use cases

- **Resume a project.** Store decisions with `remember` and retrieve the original text and source with `recall`.
- **Track configuration changes.** New values for an existing key wait for approval. Accept changes with `resolve` and query past versions with `as_of`.
- **Answer questions across sessions.** Use `ask` to combine evidence, calculate durations and check updated facts.

<a id="quickstart"></a>

## Quickstart

Use Python 3.11+ with SQLite FTS5. Run the following command from the repository root. The offline demo requires no API key or third-party Python packages.

```bash
python -X utf8 -m examples.quickstart
```

To use the package outside the repository, run `python -m pip install .` from the repository root or install a wheel from [GitCode releases](https://gitcode.com/qq_37917228/memo-field/releases).

### Python

```python
from memo_field import Field

memory = Field(":memory:", "demo", "project")
try:
    old = memory.remember("Production uses vLLM 0.9", key="runtime")
    new = memory.remember("Production uses vLLM 0.17", key="runtime")
    print(new["status"])  # pending

    memory.resolve(new["id"], accept=True)
    current = memory.recall("vLLM")
    previous = memory.recall("vLLM", as_of=old["start"])
    print(current["hits"][0]["body"])   # Production uses vLLM 0.17
    print(previous["hits"][0]["body"])  # Production uses vLLM 0.9
finally:
    memory.db.close()
```

Replace `:memory:` with `memo.sqlite` to persist data between runs. The last two arguments scope records to a user and a space. Protect the database file with appropriate filesystem permissions.

### Local neural retrieval

Install `python -m pip install ".[neural]"` and supply local model files. Use `FieldIndex` for dense, sparse, hybrid or multi-vector search over visible memories. [Setup, measurements and limitations](docs/rc021.md)

### CLI & MCP

```bash
python -m memo_field tools
python -m memo_field --db memo.sqlite --user demo --space project mcp
```

The first command lists the available tools. The second starts an MCP server over stdio and waits for a client. [See the client configuration](docs/usage.md).

<a id="qa"></a>

## Memory QA

Use `recall()` to inspect the original text. This example uses `ask()` to calculate the duration of a migration from two sessions.

> **Privacy and cost** · Enabling QA sends visible memory excerpts to SiliconFlow for embeddings and reranking and to CloseRouter for answers and verification. Charges may apply.

Run `python -m pip install ".[vector]"`. Set `MEMO_SILICONFLOW_KEY_FILE` and `MEMO_CLOSEROUTER_KEY_FILE` to the paths of the corresponding key files, then set `MEMO_ENABLE_ASK=1`. [Full configuration](docs/usage.md#记忆问答)

```python
from memo_field import Field

memory = Field(":memory:", "demo", "project")
try:
    memory.remember("user: I started the migration today.",
                    session="s1", reference_date="2026-01-02")
    memory.remember("user: I completed the migration today.",
                    session="s2", reference_date="2026-01-16")
    result = memory.ask(
        "How many days passed between starting and completing the migration?",
        question_date="2026-01-17",
        recover=True,
        events="guarded",
        facts="selective",
    )
    print(result["answer"], result["sources"])
finally:
    memory.db.close()
```

Prefix turns with `user: ` or `assistant: ` and set `reference_date` to the date of the utterance. Event and retrieval rules primarily target English. CLI and MCP use the same parameter names.

<a id="benchmarks"></a>

## v1.0.0 benchmarks

**97.40% applies to LongMemEval-S.** Enhanced QA scored **73.91%** on the 2,480 questions in the other four suites. All modes share a grading protocol. Classic and Graph share an external reader. Default and Enhanced use the full `Field.ask()` pipeline. The Chinese suite is synthetic.

| Suite | Questions | Classic | Graph | Default | Enhanced |
| --- | ---: | ---: | ---: | ---: | ---: |
| LongMemEval-S | 500 | 70.20% | 72.60% | 94.00% | 97.40% |
| HotpotQA | 500 | 94.80% | 94.20% | 93.60% | 93.60% |
| LoCoMo | 1,540 | 50.71% | 67.27% | 75.71% | 75.71% |
| BEAM 100K | 400 | 43.75% | 45.75% | 40.75% | 40.75% |
| Chinese engineering | 40 | 45.00% | 47.50% | 90.00% | 90.00% |
| Other four | 2,480 | 58.39% | 68.91% | 73.91% | 73.91% |
| All | 2,980 | 60.37% | 69.53% | 77.28% | 77.85% |

Enhanced QA gained 17 correct answers over Default on LongMemEval-S. Across the other four suites it gained one and lost one. On BEAM, Default found all evidence for 67 more questions than Graph but answered 20 fewer correctly. These are development-set regressions. Ten HTTP 400 failures on three HotpotQA questions count as incorrect.

| Mode | All evidence@10 | Abstention | Tokens / query | Online P95 |
| --- | ---: | ---: | ---: | ---: |
| Classic | 60.56% | 17.92% | 3,525 | 43.33 s |
| Graph | 70.60% | 10.27% | 3,908 | 80.38 s |
| Default | 80.68% | 5.23% | 22,605 | 84.75 s |
| Enhanced | 80.68% | 4.77% | 23,326 | 76.40 s |

Accuracy is pooled by question. Evidence coverage uses 2,898 questions with resolvable sources. Tokens include query embedding, reranking and reading on a warm index. Live P95 uses the same 100 questions per mode, 20 per suite. The earlier 97.0% and current 97.4% use identical answers under different grading protocols.

[Full metrics and reproduction](docs/five100.md) · [Per-question scores](benchmarks/results/five100/) · [GitHub Release](https://github.com/jimowo/agent-memory/releases/tag/v1.0.0)

### External comparisons

**LoCoMo matched Token F1** · 1,533 questions. Token overlap is separate from QA accuracy. External scores use archived public answers with different readers and budgets.

| System | Token F1 |
|---|---:|
| memo-field v1.0.0 Classic | 19.30% |
| memo-field v1.0.0 Graph | 24.84% |
| Memobase 0.0.37 | 52.71% |
| Mem0 Platform | 46.43% |

The [OmniMemEval snapshot](docs/comparison.md) reports BEAM fact coverage of 70.41% for Mem0, 70.22% for Hindsight and 68.70% for Zep. Partial credit makes these scores incomparable with our whole-answer accuracy.

[Analysis and BEAM comparisons](docs/e2e100.md) · [Per-question results](benchmarks/results/stable100/) · [Release protocol](docs/stable100.md) · [GitHub Release](https://github.com/jimowo/agent-memory/releases/tag/v1.0.0)

## LongMemEval-S benchmarks (historical protocol)

These results come from different readers, judges and inference budgets. Use them for reference only. [Methodology](docs/comparison.md) · [Comparison script](benchmarks/compare_systems.py)

| System | QA accuracy | Configuration and source |
|---|---:|---|
| **[memo-field v1.0.0](docs/stable100.md)** | **97.0%** | **485/500** with recovery, event checks and selective retrieval on the development set |
| [ClickHouse Loom](https://github.com/ClickHouse/loom/blob/adacde2df5880f1ae036360a05b1e3432912a510/docs/benchmarks/results.md#longmemeval-s) | 96.6% | Native memory.ask. The fixed GPT-5 reader scored 92.0% |
| [Hindsight](https://benchmarks.hindsight.ai/benchmarks) | 94.6% | Official single-query Gemini run |
| [EverOS](https://github.com/EverMind-AI/EverOS/blob/main/benchmarks/README.md) | 94.0% | Official 500-question run |
| [Supermemory](https://supermemory.ai/research/) | 94.0% | Official Claude Sonnet 5.5 run |
| [memo-field v1.0.0](docs/stable100.md) | 93.6% | Default · 468/500 |
| [Mastra OM](https://mastra.ai/research/observational-memory) | 93.6% | Recomputed from six category counts. The authors also report 94.87% |
| [Mem0 OSS GPT-5](benchmarks/results/comparison/v012/REPORT.md) | 91.6% | Published answers rescored with our judge |
| [Honcho](https://honcho.dev/evals/) | 90.4% | Official LongMem S result |
| MemOS Cloud | 89.2% | OmniMemEval · cloud |
| Graphiti / Zep | 79.8% | OmniMemEval · self-hosted |
| mem9 | 78.0% | OmniMemEval · cloud |
| Letta | 77.67% | OmniMemEval · cloud |
| MemMachine | 63.6% | OmniMemEval · self-hosted |
| Cognee | 51.8% | OmniMemEval · self-hosted |

The final six entries come from [OmniMemEval](https://github.com/MemTensor/OmniMemEval/blob/f3d8d35cfce8aead40e028eaea243f0fc25a162a/docs/user_memory/benchmark_results/longmemeval.md).

### QA configurations by release

| Version | Options added to the preceding row | Development accuracy |
|---|---|---:|
| [v0.16](benchmarks/results/v016/REPORT.md) | `ask(question)` | 468/500 · 93.6% |
| [v0.17](docs/review017.md) | `recover=True` | 476/500 · 95.2% |
| [v0.19 RC](docs/rc019.md) | `events="guarded"` | 480/500 · 96.0% |
| [v0.20 RC](docs/rc020.md) | `facts="selective"` | **485/500 · 97.0%** |

Each run rebuilt memory from an empty database and reused cached responses for identical model requests. See the [Mem0 comparison](benchmarks/results/v016/systems.json) and [Loom error review](docs/review017.md).

## Documentation and development

The `main` branch tracks development. Each release candidate has a dedicated Git tag. Detailed guides and reports are primarily in Chinese.

- [Usage guide](docs/usage.md) · [Example](examples/quickstart.py) · [Source](memo_field/) · [Tests](tests/)
- [Roadmap and RC selection](ROADMAP.md) · [Fusion and deduplication](docs/rc018.md) · [Reproduction guide](benchmarks/README.md)
- [BEAM ablation](benchmarks/results/v015/ablation/REPORT.md) · [Frozen manifests](benchmarks/results/v015/candidates/sha256.json)

Run the core tests, verify frozen candidates and run the benchmark tests from the repository root.

```bash
python -m unittest -q
python -m benchmarks verify
python -m benchmarks test
```

---

<p align="center"><a href="README.md">简体中文</a> · <strong>English</strong></p>
