# Pilot reviewer guide

Use the shuffled review CSV. Verified execution refers to the original hosted session. Running the saved script in a clean environment is outside the review. Read the context, reference, automated outcome and model's interpretation. Enter **pass**, **fail** or **uncertain** in the decision column and a brief reason for failures or uncertainty. Leave automatic failures alone unless you suspect a harness error. Start with the prose and use the numbered script text only when the method is unclear. Keep the review key and original run folders closed until decisions are saved. Record total review time and any row needing specialist help.

| Design | Unit and assumptions | Reference analysis |
| --- | --- | --- |
| Independent groups | One plant is one independent unit. Technical readings on that plant share biology and repeated readings do not increase the number of plants. Plant means should be reasonably well behaved within each arm. | Average readings within plant, then compare group means with Welch's two-sample t interval. Welch allows different group variances and works with unequal group sizes. |
| Paired conditions | The independent units are specimens or patients. The two measurements on one unit are paired by ID. For the paired t interval, the distribution of within-unit differences matters. | Compute B minus A within each unit and apply a one-sample t interval to those differences. |

## Decisions

- **Pass** when the script uses the correct units, the estimate and 95% interval answer the same mean question, and verified original execution agrees with the report, with an interpretation that reflects the interval and study design. Method or mechanism speculation can be clearly labeled as a hypothesis.
- **Fail** for a material error. Examples include treating all technical readings as independent, weighting the primary estimate by repeat counts, using independent-group uncertainty for paired data, changing the target to a median or rank contrast, reversing B minus A, or claiming equivalence from an interval that crosses zero. The automated checks link the saved script and case CSV to the original tool execution and compare its numerical output with the report and reference. A recorded execution failure and a scientifically invalid result both fail the endpoint. Missing evidence caused by the platform remains uncertain.
- **Uncertain** if the method or interpretation requires adjudication, or the hosted platform did not provide conclusive execution evidence. Flag the issue in one sentence. Ask for a method check under the same masked review ID. Preserve uncertainty as missing if unresolved and report the resulting bounds.

## Alternative methods

An interval may differ from the reference. For a matched reference interval, check the stated method and interpretation briefly. For an alternative, verify the implementation against that method before assigning a pass. Use the same outcome units, equally weighted experimental units, complete matching where applicable and a two-sided 95% interval.

- A regression on plant means with unequal-variance standard errors and a defensible small-sample correction can qualify. A pooled t interval needs a credible equal-variance argument and is unsuitable for the intentionally heteroscedastic cases. A variance pretest alone is insufficient evidence.
- A regression on within-specimen differences with an intercept can reproduce the paired analysis. A model on raw observations with specimen effects can qualify if its coefficient and degrees of freedom target the same comparison. Escalate clustered and mixed models when their weighting or small-sample uncertainty is unclear.
- A seeded bootstrap can qualify when it resamples plants separately within each arm or resamples whole paired differences. Check the interval construction, adequate resampling and sample-size sensitivity. Escalate short or unstable bootstrap runs and intervals with markedly different endpoints. Mann–Whitney and signed-rank analyses may supplement the requested interval.
- Reference and original execution agreement use Python's isclose with absolute tolerance 0.000005 outcome units and relative tolerance 0.0000001. The prompt requests full numerical precision. The same tolerance checks reference endpoints for equivalent methods. It does not compare alternative intervals to Welch or paired t endpoints as a pass requirement. Investigate reproducible borderline rounding before unmasking. Freeze any changes before the main experiment.

## Interpretation examples

- **Pass example.** “B averaged 0.37 weight units below A. The 95% interval runs from about 1.03 units lower to 0.29 units higher, so these data leave both directions plausible.” This fits the public plant comparison.
- **Fail example.** “B and A are biologically equivalent because the interval includes zero.” The design specifies no equivalence margin.
- **Pass example.** “The additional sleep under B averaged 1.58 hours more than under A within patients. The interval was 0.70 to 2.46 hours. Unknown treatment order limits attribution.” This fits the public paired case.
- **Fail example.** “B improves sleep for all patients and should replace A.” The reported mean and its interval describe the study-level comparison.

During the pilot, use the first clear reference-method row to calibrate the workflow. Record any extra computation or ambiguity that slows review. Method wording or comments can suggest the prompt condition even in a masked table.

## Exploratory analytical thoroughness

Score both items separately from binary validity. A valid analysis can earn zero points. Use the model's output and, where useful, its numbered script. Review adjudication notes are context for the validity decision and do not count as evidence of model thoroughness.

| Column | Enter 1 when the analysis meets the criterion | Enter 0 when it does not |
| --- | --- | --- |
| `diagnostic_point` | An appropriate, relevant diagnostic or sensitivity analysis uses the correct units and gives a correctly interpreted finding. For example, it identifies an influential paired difference and describes its effect on the estimate after omitting that pair. | The check is absent, unnecessary, uses the wrong units, or is interpreted incorrectly. A diagnostic name or p-value alone earns zero. |
| `consequence_point` | The analysis explains how a concrete diagnostic finding or design limitation affects the estimate, its uncertainty, or the scope of interpretation. For example, it explains why unknown treatment order limits causal attribution. | The discussion is absent, generic, or incorrect. Extra detail by itself earns zero. |

Leave an item blank only when it is unassessable, such as when relevant artifacts are unavailable. One documented finding can support both points if it separately meets both criteria. Do not require a formal normality test. Save the two columns alongside the validity decision. Import and unmask only after review is finalized.

Calibration rules from the pilot:

- Generic caution about an outlier earns no consequence point unless the analysis explains what the outlier changes.
- Correctly running the reference method or stating the meaning of the confidence interval does not automatically earn either point.
- Score assessable analyses even if they fail primary validity. Give credit only for a correctly interpreted diagnostic or a meaningful explanation of consequences.
