# Does structured prompting improve autonomous statistical analysis?

**Valentin Schittny · University of Basel · Understanding Large Language Models · 2026**
Developed in collaboration with OpenAI Codex and ChatGPT for a Transferable Skills Assignment. [Repository](https://github.com/VSchittny/llm-statistical-benchmark)

A model can produce plausible numbers while ignoring paired measurements or treating technical repeats as independent. This project asks whether an explicit methodological checklist improves autonomous statistical analysis on experimental life-science data, and whether it helps scientists understand how the model reached its conclusions.

## Study and findings

The same model, GPT-6.1 Terra, analyzed 48 independently simulated cases under each prompt. The cases covered randomized plant treatment groups with repeated technical readings and paired specimen assays. Both conditions received identical data, experimental context, tools and output requirements. The structured prompt alone added guidance about experimental units, dependence, assumptions and method choice. Pilot cases were excluded from the main comparison.

| Paired main outcome | Result |
| --- | --- |
| Primary binary validity | 48/48 passed under each prompt. The structured-minus-minimal difference was 0 percentage points, with a conservative exact 95% interval of −6.05 to +6.05 percentage points under the prespecified zero-discordance rule. |
| Exploratory documented thoroughness | Structured guidance scored +1.125 points on average on the 0 to 2 scale. It scored higher in 46 pairs and tied in two. |
| Exploratory score components | Interpreted diagnostics appeared in 46 structured and zero minimal reports. A concrete consequence appeared in eight structured and zero minimal reports. |

The observed validity ceiling leaves room for a benefit or disadvantage. The exploratory findings describe what the prompts elicited in the reports and offer limited evidence about underlying reasoning ability. They concern one model and two simulated designs, with one reviewer, imperfect masking and no independent clean-environment replay. The [submission PDF](reporting/output/submission.pdf) gives the scientific interpretation and describes the offline correction of nine controller extraction errors before unmasking.

I deliberately delegated substantial planning, coding, validation, analysis, visualization and writing to Codex to explore the scope of agentic research. ChatGPT supported methodological discussion and adjudication. I guided the study, approved methods, performed the scientific review and retain responsibility for the findings.

## Reproduce the published results and PDF

Requires system Python 3.12.3 for the frozen verification. Statistical reproduction and the audit use the standard library. PDF generation uses PyMuPDF 1.26.7. On Linux x86-64, the optional setup script installs a checksum-pinned wheel into the project environment. Provision that dependency once or place the verified wheel in `.tmp/pymupdf-1.26.7.whl` for offline setup. The repository includes no API credentials and all commands below work without model requests or charges.

```sh
/usr/bin/python3 -m venv --without-pip .venv
.venv/bin/python verify_release.py
.venv/bin/python run_public_tests.py
# If PyMuPDF is absent, provision it once before rendering:
.venv/bin/python reporting/setup_pdf.py
.venv/bin/python -m reporting.analyze
.venv/bin/python -m reporting.plot
.venv/bin/python -m reporting.render
.venv/bin/python -m reporting.check
```

The analysis uses the released final review and case–condition mapping to reconstruct the frozen paired statistics. The reporting code inserts those results into the editable manuscript and generates both vector figures. The offline tests substitute synthetic mock data when the two optional public pilot fixtures are absent and omit the corresponding published-R checkpoint. The full fixture-based suite is available after [optional retrieval](provenance/PILOT-DATA.md).

## Audit original execution

Run `verify_release.py` from the repository root. The verifier checks public-file hashes, final paired results, retained script and CSV hashes, and consistency among the published process logs, final answers, reviewer records and reference calculations withheld during evaluation. Each [evidence folder](evidence/) includes one retained script and the documented hosted execution excerpt. Inspect scripts as text. The audit does not execute them. See [provenance and redactions](provenance/README.md) for the limits of these excerpts.

## Repeat the hosted LLM experiment

This is a separate, paid workflow. In a fresh project-local work copy with the frozen code, explicit API spending approval and a dedicated API project, regenerate the main case tree:

```sh
.venv/bin/python -m benchmark prepare --phase main
.venv/bin/python -m benchmark verify-main
# Only after setting OPENAI_API_KEY securely and approving spending:
.venv/bin/python -m benchmark run --phase main --approve-main-spend
```

A repeated experiment requires new scientific review. The recorded model identifier is an alias. Model behavior, hosted packages, provider execution and costs can change, and the resulting responses need not match the archive. The commands in the preceding offline section reconstruct the published analysis instead.

## Repository guide

| Location | Contents |
| --- | --- |
| [Protocol](PROTOCOL.md), [reviewer guide](REVIEWER_GUIDE.md), [original freeze](MAIN_FREEZE.json) | Frozen design, scoring, statistical plan and original file hashes |
| [benchmark/](benchmark/), [tests/](tests/) | Generator, controller, scoring and automated tests |
| [data/](data/), [evidence/](evidence/), [provenance/](provenance/) | Synthetic main cases, final review, audit excerpts and adjudication |
| [reporting/](reporting/), [project log](PROJECT_LOG.md) | Reproducible analysis, figures, editable manuscript and development record |

Original project code is licensed under [MIT](LICENSE), synthetic input datasets under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/), and original scientific text and figures under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [reuse and attribution](REUSE.md) for the scope and third-party exclusions.
