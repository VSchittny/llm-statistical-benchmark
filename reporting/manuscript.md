# Structured prompting improves analytical thoroughness without changing observed statistical validity in an LLM benchmark
@ Valentin Schittny
% University of Basel · Understanding Large Language Models · 2026 · Transferable Skills Assignment
~ Developed in collaboration with OpenAI Codex and ChatGPT

## Problem
In experimental life sciences, plausible numbers can conceal errors such as treating repeated readings as independent or ignoring paired measurements. A short methodological checklist might improve the validity of an LLM analysis or make its reasoning easier to audit. I compared minimal and structured prompting to distinguish those outcomes.

## Methods
**Cases and intervention.** GPT-6.1 Terra analyzed each of {{n_pairs}} independent simulated cases under both prompts. Cases were drawn from an equal mixture of randomized plant-group experiments with technical repeats and paired specimen assays ({{ind_n}} and {{paired_n}} realized). Group sizes, repeat counts, outcome variances, within-specimen correlation and true effects varied. Each trial used a fresh hosted Code Interpreter container. Case and within-case prompt order were randomized. Both conditions received the same CSV and design description and were asked to return an estimate, interval, interpretation and Python script. Only the structured prompt added the checklist (Fig. 1).

[[PROMPTS]]
! Figure 1. Excerpts from the frozen prompts for the same paired-assay case. The shared brief and case are abbreviated; the blue text is the added checklist excerpt.

**Evaluation and analysis.** Validity required correct units and estimand, a defensible method and interval, an appropriate interpretation, and agreement among verified script output, the report and private references. References used Welch intervals on plant means and paired t intervals on specimen differences. Valid alternatives were eligible. I verified that the archived script generated the reported numbers in its original container. A masked review assessed scientific judgments. The primary estimate was the paired pass-rate difference (structured minus minimal), with a 95% Newcombe interval [1] or the prespecified exact bound if no pair disagreed. An exploratory 0 to 2 score, added during the pilot before main data collection, awarded one point each for an interpreted, relevant diagnostic and a concrete consequence for inference. Scores were compared descriptively within cases. All pilot cases were excluded.

===

## Results
Minimal and structured guidance passed {{pass_a}}/{{n_pairs}} and {{pass_b}}/{{n_pairs}} cases, respectively. Observed validity was {{pass_percent}}% in both conditions, with no discordant pairs or missing outcomes. The paired validity difference was {{primary_diff}} percentage points (95% interval {{primary_lo}} to {{primary_hi}}). The prespecified exact upper bound on the probability of discordance was {{discordance_bound}}%, which also bounds the absolute difference in pass rates.

Structured prompting scored {{thorough_diff}} points higher on average in exploratory thoroughness. It scored higher in {{higher}} pairs, tied in {{tied}} and scored lower in {{lower}} (Fig. 2). Interpreted diagnostics were documented in {{diagnostic_b}} structured and {{diagnostic_a}} minimal analyses. A concrete consequence was discussed in {{consequence_b}} structured and {{consequence_a}} minimal analyses ({{n_pairs}} per condition).

[[FIGURE]]
! Figure 2. Paired effects, structured minus minimal. A shows the primary estimate and conservative exact 95% interval. B counts cases at each exploratory score difference.

## Discussion
Identical pass rates suggest a ceiling for these scenarios. The interval still permits a benefit or disadvantage, so equivalence is unestablished. Structured guidance improved the documentation available for audit. A scientist can use an interpreted diagnostic to judge whether an interval is sensitive to the data structure and whether the assumptions warrant further investigation. Because the prompt explicitly elicited those behaviors, higher exploratory scores establish more documented reasoning, with limited evidence about underlying capability. Generalization is limited by one model, two simulation designs, subjective judgments by one reviewer and imperfect masking. Verified original execution leaves clean-environment reproducibility untested.

Automation also shaped what appeared to be a model failure. The controller initially flagged {{recovered}} valid responses by joining progress commentary to final JSON. Before unmasking, offline extraction and checks against archived execution and references corrected the error. No additional model attempts were provided. This illustrates why agentic workflows benefit from deterministic checks where possible, independent verification against traceable evidence and human adjudication.

**AI collaboration.** I deliberately delegated technical and writing work to explore how autonomously an agent could support research. Codex contributed to planning, implementation, validation, execution infrastructure, statistical evaluation, figures and writing. ChatGPT supported methodological discussion and adjudication. I guided the study, evaluated alternatives, approved methods, reviewed the analyses, resolved uncertainties and retain scientific responsibility.

**Code and data availability.** https://github.com/VSchittny/llm-statistical-benchmark

! [1] Newcombe RG. Improved confidence intervals for the difference between binomial proportions based on paired data. Statistics in Medicine. 1998, 17(22), 2635–2650.
