# Final analysis and submission

The editable report is [manuscript.md](manuscript.md). A small renderer fills its numeric placeholders from the unmasked statistical summary. The revised report credits Valentin Schittny. The original draft is preserved in the private research archive.

From the repository root, using the project Python 3.12.3 environment:

```sh
.venv/bin/python -m reporting.analyze
.venv/bin/python -m reporting.plot
.venv/bin/python -m reporting.render
.venv/bin/python -m reporting.check
.venv/bin/python run_public_tests.py
```

If PyMuPDF is missing, first run `.venv/bin/python reporting/setup_pdf.py` on the project Linux x86-64 environment. It downloads the checksum-pinned PyMuPDF 1.26.7 wheel into the project cache and installs it into the project virtual environment. The statistical analysis uses only the Python standard library.

The workflow reads the released finalized review, condition mapping and aggregate usage. The original provider ledger remains in the private research archive. The workflow never calls an API or executes generated model code. The frozen `benchmark` code supplies the prespecified paired interval. The post-freeze archive extractor is retained separately from the frozen benchmark.

Outputs are in [output/](output/). The report embeds the two separate vector figures without rasterizing it. Page previews are generated under `.tmp/report-preview/` for visual inspection.
