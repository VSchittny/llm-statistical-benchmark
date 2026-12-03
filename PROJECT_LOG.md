# Project log

## 2026-12-02 — Phase 1 proposal

- Confirmed the public course README requires two or more approaches, inferential results and a report of at most two pages, due December 11.
- Proposed paired prompt comparisons on independently generated experiments. Public teaching datasets are useful as numerical checks and pilot inputs, but a handful of familiar sources gives weak precision and contamination control for the main comparison.
- Proposed two designs, a binary validity outcome and a short blinded review for judgments that code cannot settle. The main target is the specified simulation population.
- Checked local CLI help and system Python. Codex 0.163.0 supports fresh noninteractive sessions and JSONL. A harmless user/network namespace command succeeded in this shell. It did not validate filesystem isolation, benchmark authentication or plan quota.
- Reviewed a hosted execution fallback with published API prices. Account eligibility, actual usage and the safety of the local candidate remain unresolved.
- Added workspace rules and ignore patterns. Awaiting design approval. No dependencies installed, model runs conducted or charges initiated for the benchmark.

## Phase 2 preparation · awaiting pilot spending approval

- User approved the design and selected Responses API with hosted Code Interpreter. User specified USD 20 total, USD 10 separate reserve and a USD 3 pilot cap subject to explicit execution approval.
- Created fixed pilot and provisional main manifests, private arithmetic references, the journaled controller, masked review export and paired summary. Used varying replicate counts, group balance and variances to test plausible departures from textbook examples without withholding design information.
- System Python lacked ensurepip. Created a project-local environment with --without-pip and implemented the local workflow with standard-library code. No external dependencies or global changes were needed.
- Matched published R checks for both pilot datasets. Mock tests cover the eight-trial round trip, interrupted-run recovery from archived output, spending stop, mask and scoring. Mock numbers are fixtures only.
- Budget forecast assumes two containers per trial and remains below the approved planning total. Real account access, response parameters, file export, hosted replay, reviewer timing, ceiling and billing remain to be checked after approval. No API calls or benchmark charges at this checkpoint.

## Phase 2 · first live trial interrupted during export

- The user ran pilot-04-B. The analysis response and two completed Code Interpreter calls were archived. Listing the files succeeded and returned the assistant-created analysis.py with bytes set to null. Comparing that value with an integer raised TypeError before download or replay.
- Preserved the existing trial and ledger. It records 3,072 input tokens, 1,218 output tokens and USD 0.03993 conservative accrual including one container. No replay or pending request appeared in the ledger at inspection.
- File export now treats missing or null size as unknown. It reads at most 30,001 bytes from the content endpoint, accepts only 1–30,000 bytes and checks a known size against downloaded content. Rejected oversized downloads and definitive container unavailability are recorded without an unresolved spend entry.
- The archived completed tool call contains a unique literal write of the 1,948-byte script. Verified offline that it can be extracted without evaluating generated code. The optional recovery command preserves the source and records its checksum and provenance. A resumed run reuses the paid analysis and sends the saved script only to a fresh hosted replay container. Direct download remains available when the original container is active.
- Five offline tests passed, including null or absent metadata, size boundaries and recovery after an unavailable container without reissuing the paid analysis. No live requests were made during repair. Live replay remains unverified.

## Phase 2 · first live replay verified offline

- The replay response contained one completed tool call in a fresh container. It prepended a read-only /mnt/data directory listing to the exact requested wrapper. The raw string check rejected that prefix. Inspection also found a blank line between subprocess stdout and the exit marker, which the old parser would have treated as the result line.
- Verified the original and replay CSV uploads and the replay script upload against their archived request fingerprints. Confirmed the recovered script, upload receipts, distinct container IDs, archived request and the hosted subprocess logs with exit code zero. The numbers match the analysis and private paired t reference within tolerance. The largest endpoint difference is about 6.53e-11 fluorescence units.
- The verifier accepts only the original wrapper or that wrapper preceded by the exact observed directory listing. It ignores blank log lines and still requires a completed tool call, correct container and exit marker. Regression tests reject extra file-modifying code and detect changes to the archived evidence.
- Saved replay-verification.json alongside the original result and API artifacts. The controller and scoring workflow read the verified result from that separate record. Six offline tests passed. Ledger accrual remained USD 0.073112 with no pending requests. No API calls or additional pilot trials were initiated.
- If the model continues to alter the replay wrapper, prefer a hosted sandbox with a direct process-execution interface, checksum verification of the uploaded inputs, and captured exit status and stdout. This would remove the need for a second model to transcribe the replay command and would require validation before any switch.

## Phase 2 · second trial and replay architecture review

- The second run, pilot-04-A, exported a 1,569-byte script. Its downloaded bytes match the literal written in the completed analysis tool call. That call executed the script on the case CSV in the analysis container and printed estimate 0.85258 and 95% CI [−0.016486732866121012, 1.721646732866121]. Those numbers match the report and private paired t reference within tolerance.
- The separate replay request completed only a directory listing. The next tool item contains the exact requested wrapper but is marked interpreting and has no output or exit marker. The replay response reports reaching the one-tool-call limit. This is a replay infrastructure failure. Independent reproduction remains unverified. No verification record was written, and the pilot remains paused.
- The Responses Containers API documents lifecycle and files, with execution via a model tool call. Agents pre-warm setup commands can run without a model turn, but the documented artifact download workflow publishes outputs after a turn. A direct sandbox command API such as E2B would remove the replay model with a separate account and pinned environment. A simpler same-session execution audit would change the outcome to verified in-session execution and reference agreement and would require approval of that narrower claim.
- Estimated accrual is USD 0.14271 with zero pending requests. No existing artifacts or spending records were changed, no credentials accessed, and no live requests made during diagnosis.

## Phase 2 · endpoint amended to verified original execution

- The user approved removing mandatory independent replay. The question now concerns statistical validity supported by original-session execution. Clean-environment reproducibility and script portability are outside the endpoint. Historical replay responses, status records, verification and ledger entries were preserved.
- Both pilot-04 analyses satisfy the revised criteria on direct inspection. Their original final tool cells wrote exactly the retained scripts, invoked them on the uploaded CSV and produced the reported numbers. The paired methods preserve specimen IDs and the signed B−A contrast, the intervals agree with the private reference and both interpretations acknowledge that the interval includes zero. The automated workflow records both as eligible for masked review. This audit is unmasked and concerns one pilot pair only. Separate execution-verification files preserve provenance without changing original results.
- Future trials use one analysis request and one container. A fixed final tool cell hashes the exported script and supplied CSV and records the subprocess exit status and stdout. The controller verifies the cell and evidence offline, treats missing provider evidence as infrastructure and keeps separate reasons for model protocol and statistical failures. The first pair predates this shared operational instruction. All pilot cases remain excluded from the main comparison.
- Mock tests cover one request and one container per trial, resume, evidence tampering and missing logs. The next live trial, pilot-03-A, must establish field and log behaviour for the new cell. No paid calls were made and main execution remains gated.
- Estimated accrual is USD 0.14271. At USD 0.0675 per new trial, forecast another USD 0.405 for the pilot and USD 7.03 for the complete project including historical spend. Pilot and total caps stay at USD 3 and USD 20.

## Phase 2 · pilot ready for masked review

- Confirmed eight archived original executions and eight matching masked rows and script copies. Six used the checksum cell and two used verified original tool transcripts. All eight estimates and intervals matched their references within tolerance. Human decisions are still blank and the arm-level summary has not been generated.
- The six post-amendment sessions completed without reported infrastructure interruptions or new replay requests. The ledger shows USD 0.372674 estimated accrual, including USD 0.306552 for analysis and USD 0.066122 for historical replay, with zero pending requests.
- Automated numerical success on all eight runs flags possible saturation. Masked review is pending and the four pilot pairs are excluded from the main comparison. Main execution remains gated.

## Phase 2 · AI-assisted pilot review and masked adjudication

- The user completed preliminary review with AI-assisted statistical discussion. Some pilot prompt assignments were inadvertently revealed during earlier infrastructure troubleshooting, so the pilot review cannot be described as fully blinded. The current adjudication used the masked review table and public paired data without consulting the condition key. Final review decisions remain the user's responsibility.
- For R007 and R008, examined the normal Q–Q plot, adjusted skewness and ten leave-one-patient-out intervals for the same mean paired contrast. The upper tail and influence of the largest difference warrant a coverage caveat. Recommended applying the same method ruling to both rows and keeping analytical thoroughness separate from validity.
- Proposed an exploratory two-item thoroughness score for discussion after the pilot. No protocol or review decisions were changed. No condition-level summary was generated and no API requests were made.

## Phase 2 · final binary pilot decisions and exploratory scoring calibration

- Recorded eight user-approved binary passes in the existing masked table. Added identical adjudication notes for R007 and R008 on right skew, the leave-one-patient-out sensitivity and approximate coverage of the paired t interval. The mean contrast and all ten pairs were retained.
- Added blank masked fields for a relevant data-specific diagnostic and a meaningful discussion of consequences. This exploratory outcome was introduced in response to pilot observations before any main data collection. It is summarized descriptively on complete pairs independently of primary validity. Pilot scores are for rubric calibration and are excluded from all main comparisons.
- Updated the protocol and reviewer guide. The pilot accrued USD 0.372674. Extrapolating the revised workflow gives USD 3.68 incremental for the main trials, or USD 4.05 total. A conservative total estimate is USD 6.85. The main execution gate remains closed and no live API requests were made.

## Phase 2 close · main protocol freeze approved

- Imported the user's eight AI-assisted calibration scores after eight validity passes were finalized. Four of four pilot pairs passed in both arms. All four thoroughness differences were +1 for structured minus minimal. This is descriptive calibration under partially disclosed pilot conditions and is excluded from main inference.
- Clarified that generic outlier caution does not earn a consequence point, ordinary reference arithmetic and interval interpretation do not automatically earn points, and assessable outputs are scored independently of binary validity.
- The user approved the final main protocol on December 2, 2026. Prepared v1.0 checksums for the exact main schedule, generated CSVs and private references plus protocol, review guide, software and tests. The operator must explicitly enable main spending in the credential-bearing terminal. No live request was sent and no main result was generated during this freeze.

## Phase 3 · final condition-masked audit awaiting approval

- The user reviewed all 96 main analyses in approximately 57 active minutes, excluding subsequent AI-assisted discussion and scoring corrections. The user changed consequence_point from 1 to 0 for R005, R019, R022, R024, R035, R041, R043, R057, R065, R067, R076, R078, R079, R081, R085, R090 and R094. Standard interval interpretation, uncertainty about effect magnitude and reference-method implementation do not independently meet the criterion. The user also corrected an accidental entry in an unnamed CSV column for R075. The saved CSV has 20 named fields and no extra column.
- Verified 96 unique masked IDs, permitted field values, complete schedule-to-artifact correspondence, 96 distinct containers and 480 completed main request records. Retained scripts, case hashes, execution evidence and archived prompt/request fingerprints matched. The frozen protocol, software, case inputs and references verified against the tag and manifest. Spreadsheet numeric rounding in the saved review copy was at most 5.0e-10 outcome units. Raw artifacts and the completed review CSV were preserved.
- The nine automated JSON failures were controller false negatives. Each provider response completed with a distinct, valid final-answer JSON object and verified original execution. The frozen parser concatenates progress commentary and the final JSON, causing parse rejection. All nine final numbers agree with the private references. They used 1,153–1,390 of 5,000 output tokens and three or four of five tool calls. No incomplete reason or clarification request was found. Proposed offline recovery from the actual final-answer messages and masked adjudication under the unchanged criteria. No decision or code change was applied.
- Reviewed diagnostic and consequence scoring against the frozen guide. Proposed scoring the nine recovered final answers and associated tool evidence, and reconsidering whether the consequence points for R045, R087 and R091 reflect concrete consequences. No reviewer judgments were changed. No arm-level summary, reruns or API requests were made.

## Phase 3 · masked extraction recovery approved

- The user approved treating nine archived JSON classifications as controller errors and requested final scientific adjudication of the recovered reports. The frozen parser joined all output-text messages, including commentary, before attempting JSON decoding. The standalone post-freeze audit extracts only the single completed message explicitly labelled final_answer from a completed response. It accepts JSON from that message alone, without salvaging commentary, tool text or incomplete final reports.
- Applied the same extraction offline to all 96 archives. Eighty-seven reports were unchanged. Nine supplied complete, valid final-answer objects. Each recovered report passed the unchanged automated checks and agreed with verified original execution and the private numerical reference. Saved response and message identifiers, script and data hashes, old classifications and new automated outcomes in separate masked audit records.
- Preserved the freeze tag, frozen implementation, archived responses, original classifications and user review CSV. Added separate offline regression tests for commentary followed by final JSON and for malformed or incomplete response rejection. Nine offline tests passed.
- Recorded the user's approved consequence-point reductions from 1 to 0 for R045, R087 and R091 in the separate audit index for later integration. The recovered review table has nine rows with proposed thoroughness scores and blank reviewer decision fields. No arm-level analysis, repeat model runs or paid requests were made.

## Phase 3 · final masked review adjudication

- The user completed masked scientific review of the nine recovered reports and approved all nine primary validity passes. Applied the previously approved consequence-point reductions for R045, R087 and R091. R027 received zero for consequence because the final delivered analysis does not explain a concrete methodological implication.
- Applied the frozen guide's requirement for an interpreted finding to the final delivered report and retained script consistently with the earlier review. R004 and R027 received zero for diagnostic: their diagnostic interpretations were confined to progress commentary. R004's delivered script prints a Shapiro–Wilk result without interpreting it. R027's delivered script adds no interpreted diagnostic. R036 retains its point because its final method reports the observed low skew of the paired differences.
- Saved a separate 96-row finalized masked review and per-field provenance under artifacts/main/final-answer-audit. Confirmed all validity judgments and both binary items are complete, that only the nine recovery rows and three other approved correction rows changed, and that the source review and recovery artifacts match their hashes. The frozen code and protocol remain unchanged. The condition key was not read, and no arm-level output or API request was made.

## Phase 3 · final analysis and submission report

- The user approved the finalized masked review and authorized unmasking. The final analysis uses that exact review, verifies its SHA-256 and adjudication sources, and joins its 96 rows to the original main-only condition key.
- All 48 pairs passed both prompts. The structured-minus-minimal difference was 0 percentage points with the frozen exact zero-discordance interval of −6.05 to +6.05 percentage points. No primary outcomes were missing. Exploratory paired thoroughness differences were 0 for two cases, +1 for 38 and +2 for eight, for a mean +1.125. The main ledger estimate was USD 3.675477 and total with pilot was USD 4.048151.
- Created a separate post-experiment analysis, vector figure, editable manuscript and two-page PDF. PDF rendering uses a checksum-pinned PyMuPDF wheel installed only in the project environment. The manuscript title block uses the configured Git display name and explicitly acknowledges Codex and ChatGPT. The report documents the human review and controller extraction audit.
- Reproduced the summary and checked report numbers and page count programmatically. Rasterized and visually inspected both final PDF pages. The offline tests passed and the protocol-freeze tag was preserved. No benchmark analyses were rerun and no API requests were made.

## Phase 3 · publication-style manuscript revision

- Preserved the initial manuscript and PDF byte for byte under reporting/original. Revised the narrative and two-page layout with justified serif body text, the author's full name, course details and prominent collaboration acknowledgement.
- Added a vector comparison using excerpts from the frozen shared prompt, structured checklist and paired case. Improved plot labels and added descriptive thoroughness component counts calculated from the finalized review. Diagnostics were documented in 46 structured and zero minimal analyses, and consequences in eight structured and zero minimal analyses.
- Expanded the practical discussion of the validity ceiling, documented reasoning, and infrastructure misclassification. The manuscript describes deliberate AI delegation and the author's scientific oversight. The 57-minute active review measurement remains in this log.
- Verified the unchanged primary and exploratory paired results, prompt excerpts, figures, and final two-page PDF. Rendered and visually inspected both pages. No experimental analyses were rerun and no API requests were made.

## Public submission package

- The author approved MIT for original code, CC0 1.0 for synthetic input datasets and CC BY 4.0 for original scientific text and figures. The public reuse notice gives attribution and retains third-party exclusions.
- Added the public GitHub URL to the manuscript and README. The manuscript revision adds only the code and data availability statement. The final public commit identity uses the author's GitHub-provided noreply address. The private project history, freeze and original records are preserved.
