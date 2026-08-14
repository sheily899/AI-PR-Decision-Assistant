# Final Evaluation Metric Design

Date: 2026-08-13

Scope: This audit designs the final Evaluation Layer for PR Decision Assistant. It does not change Agents, prompts,
models, datasets, confidence thresholds, or metric code. It reviews what the current system can honestly prove and
what still needs human or product validation.

## 2026-08-14 Final Status Update

The design in this document has now been partially executed. The final evidence summary is recorded in
`docs/final-experiment-evidence-summary.md`, and the machine-readable KPI table is recorded in
`docs/final-evaluation-kpi-results.json`.

The most important change from the design-only state is that End-to-End Trace Coverage has been implemented for the
business-semantics benchmark using 32 frozen atomic obligations:

| Metric | Final result | Status |
|---|---:|---|
| Requirement+Diff Strict E2E Trace Coverage | 23/32 = 0.719 | Final KPI with human-reviewed L2 adjustment |
| Requirement+Diff L1 Strict E2E | 13/19 = 0.684 | AI blind adjudication; future human audit recommended |
| Requirement+Diff L2 Strict E2E | 10/13 = 0.769 | Fully human-reviewed after original AI blind 13/13 |
| Diff-only L3 Strict E2E | 0/32 = 0.000 | Baseline |

The original L2 AI blind result of 13/13 is not used as a final KPI. It was manually reviewed at atomic-obligation
granularity and adjusted to 10/13 because three obligations had insufficient mapping/focus grounding. Focus Quality
Judge automation remains diagnostic only; its grounding agreement with revised owner labels was 19/30 with Cohen's
kappa 0.295.

## Product Evaluation Question

PR Decision Assistant is not a bug scanner and does not approve or reject pull requests. The product promise is:
given a requirement source and a PR Diff, help a reviewer understand which requirement points matter, where the
change touches them, and what evidence-supported review questions deserve attention first.

Therefore, a metric is useful only if it tests one part of this chain:

```text
Requirement -> Correct Code Evidence -> Evidence-Supported Review Focus
```

Metrics that reward longer output, unsupported speculation, or lexical similarity alone are not suitable final KPIs.
They may remain diagnostic tools, but they should not be used to claim product value.

## Existing Evidence Base

| Evidence source | What it contributes | Main limitation |
|---|---|---|
| `SPEC.md` sections 6, 7, 9.1, 9.1.1, 13 | Agent responsibilities, evidence contract, quality gates, split explicit vs code-derived scoring | Some historical report text still preserves old mixed metrics for traceability |
| `src/pr_decision/evaluation/metrics.py` and `runner.py` | Current deterministic proxy metrics: requirement recall, mapping precision, focus recall, evidence validity, unsupported claim rate, capability labels | Focus is lexical; mapping is file-level and not yet support-aware |
| `src/pr_decision/evaluation/dataset.py` | Frozen GT schema: requirement labels, mapping labels, review focus labels, code semantics labels, L1 source verification | Historical maintenance cases predate the explicit/code-derived split |
| Business semantics benchmark `n=23` | 23 explicit-input cases, including L1=12 and L2=11 | No frozen code-derived semantic constraints yet |
| Maintenance benchmark `n=11` reports | Code-derived semantic labels and error analysis around hidden behavior constraints | Not a clean explicit requirement extraction benchmark |
| `docs/phase2-capability-baseline.md` | Establishes explicit vs semantic capability split | Requirement Interpreter produces no scoreable code-derived channel in saved sessions |
| `docs/phase2-few-shot-ablation-outcome.md` | Shows two-channel/few-shot experiment did not meet expansion gate | Not a final capability result |
| `docs/error-analysis-2026-08-09.md` and `docs/explicit-semantic-reclassification.md` | Shows many old "requirement misses" were actually code semantic constraints | Manual audit, small sample |

Current headline numbers that can be used, with caveats:

| Track | Metric | Current result | Honest interpretation |
|---|---:|---:|---|
| Business semantics n=23 | Explicit Requirement Recall, Requirement+Diff | 0.751 | Strong directional evidence that supplied business requirements help requirement extraction |
| Business semantics n=23 | Diff-only Explicit Requirement Recall | 0.000 | Expected: no requirement source is provided |
| Business semantics L1 n=12 | Explicit Requirement Recall, Requirement+Diff | 0.773 | Best current evidence for "formal requirement + Diff" value |
| Business semantics L2 n=11 | Explicit Requirement Recall, Requirement+Diff | 0.727 | PR descriptions also support explicit requirement extraction |
| Maintenance n=11 | Explicit Requirement Recall, Requirement+Diff | 0.333, only 1 scoreable case | Not enough to characterize maintenance explicit extraction |
| Maintenance n=11 | Semantic Constraint baseline through Requirement Interpreter | 0.000 | Current Requirement Interpreter contract emits no scoreable Diff-cited semantic constraints |
| CodeSemanticReconciler audit | Evidence-covered labels | 11/16 | Experimental evidence-location signal, not final semantic correctness or Risk improvement |

## External Research Fit

Requirements traceability literature commonly evaluates recovered links with precision, recall, F1, and ranking
metrics. This supports measuring requirement-to-code trace correctness, but it does not justify treating any cited
file as correct evidence; the link must support the requirement. TraceLLM also supports separating prompt/model
experiments from task difficulty and label design. The project already reflects this by separating Explicit
Requirement Recall from Semantic Constraint Recall.

Code review benchmarks increasingly evaluate review comprehension in stages, such as identifying relevant context,
localizing the change, and producing useful review questions. CodeReviewQA is relevant as a staged-comprehension
reference, but its task is not identical to this product. We should borrow the staged evaluation idea, not its exact
scores.

AWS Assess Workbench and related AWS guidance emphasize traceable findings, completeness, specificity, actionability,
and evaluation tailored to the use case. These are highly relevant to the product layer, but they are not deterministic
offline labels by themselves. They require a rubric and human calibration before becoming KPIs.

LLM-as-a-Judge research consistently warns about judge bias and incomplete agreement with humans. Judge scores should
not be final KPIs until calibrated against human labels using agreement statistics such as Cohen's kappa for categorical
labels and rank correlation for ordered scores.

References used:

- TraceLLM: Alturayeif et al., 2026, Requirements Engineering, DOI `10.1007/s00766-026-00460-1`.
- CodeReviewQA: Findings of ACL 2025 paper page, https://aclanthology.org/2025.findings-acl.476/
- AWS sample Assess Workbench, https://github.com/aws-samples/sample-assess-workbench
- AWS generative AI lifecycle evaluation guidance, https://docs.aws.amazon.com/prescriptive-guidance/latest/gen-ai-lifecycle-operational-excellence/dev-experimenting-quality.html
- CoEST/TraceLab-style requirements traceability benchmarks are used only as contextual references for trace recovery,
  not as direct pass/fail thresholds for this product.

## Metric Audit

| Metric | Measures | Agent / chain | Calculation method | Ground Truth | Currently computable | Gaming risk | Final KPI |
|---|---|---|---|---|---|---|---|
| Explicit Requirement Recall | Whether author-stated requirements are extracted | Requirement Interpreter | Matched explicit-input GT requirements over frozen explicit GT denominator | `ground_truth.requirement_points` with `requirement_label_origin=explicit_input` | Yes for business n=23; weak for maintenance n=11 | Low if denominator is frozen; lexical matching can undercount | Yes |
| Explicit Requirement Precision | Whether extracted explicit requirements are supported by the input requirement text | Requirement Interpreter | Human or deterministic source-support check over output claims citing `EV-REQ-INPUT` | Needs claim-level support labels or calibrated judge | Not yet as automatic final metric | High: model can output many plausible but unsupported requirements | Diagnostic now; KPI after calibration |
| Mapping Precision | Whether claimed mapped code locations are correct | Change Mapper | Correct mapping claims over predicted mapping claims; must score claim-cited evidence, not selector candidates | `ground_truth.mapping` | Partly; current metric is file-level and claim-cited, but not fully support-aware | Medium: broad claims or many files can obscure weak support | Yes, after definition tightens to support-aware precision |
| Mapping Recall | Whether GT code evidence is found | Change Mapper | GT mapping evidence covered by at least one correct mapping claim | `ground_truth.mapping` | Not fully implemented | Medium: can cite many hunks unless prediction budget is fixed | Diagnostic, likely future KPI |
| Evidence Grounding / Validity | Whether Review Focus cites real and relevant requirement + code evidence | Risk Synthesizer / full chain | For each focus, cited requirement evidence exists, code evidence exists, code path/line is valid, and both are relevant to the claim | Existing GT + session evidence can validate existence; relevance needs support check | Existence yes; relevance only partly | Medium: citing any valid hunk is not enough | Yes, with relevance requirement |
| End-to-End Trace Coverage | Whether frozen requirements survive the full chain into useful review focus | Full chain | Count frozen GT requirements that have correct requirement extraction, correct code evidence, and at least one supported review focus; divide by frozen GT requirements | `requirement_points`, `mapping`, `review_focus` | Not currently implemented; current data has enough structure to design it | Low if denominator is frozen and max focus count is fixed | Yes |
| Focus Quality: Relevance | Whether the focus is about the current change and requirement | Risk Synthesizer | Human rubric; optionally calibrated judge after agreement check | Human labels over sampled focus outputs | Not yet | High if uncalibrated LLM judge rewards fluent guesses | Human-calibrated metric |
| Focus Quality: Specificity | Whether the reviewer question points to concrete behavior/code area | Risk Synthesizer | Human rubric on 0/1/2 or 1-5 scale; code location specificity required | Human labels | Not yet | High if detailed hallucinations score well | Human-calibrated metric |
| Focus Quality: Actionability | Whether a reviewer knows the next verification step | Risk Synthesizer | Human rubric; must fail if grounding fails | Human labels | Not yet | High without grounding gate | Human-calibrated metric |
| Unsupported Claim / False Positive Rate | How many top focus items lack current evidence support | Risk Synthesizer | Unsupported top focus count over top focus count, including plausible but ungrounded expansion guesses | Existing evidence plus human support review for semantic relevance | Partly; current metric checks evidence IDs and valid diff lines, not full semantic support | Low if semantic support is audited | Yes |
| Semantic Constraint Coverage | Whether code-only hidden behavior constraints are discovered | Experimental CodeSemanticReconciler or future semantic channel | Frozen code-derived constraints covered by output constraints, with precision against generated constraints | `code_semantics.constraints` | Experimental only; existing 11/16 evidence-covered audit is not final correctness | High: same hunk does not imply same semantic constraint | Experimental |
| Focus Recall@3 lexical proxy | Lexical overlap with frozen reviewer questions | Risk Synthesizer | Token overlap between GT question and output question | `ground_truth.review_focus` | Yes | High: paraphrases undercount; keyword stuffing can overcount | No, diagnostic only |
| Search Space Reduction | How much diff context was narrowed | Change Mapper | Selected hunks over total hunks | Diff/session evidence | Yes | High: narrower is not better if wrong | Diagnostic only |
| Cost / latency / schema failure | Operational reliability and cost | Orchestrator / ToolLoop | Session metrics | Session artifacts | Partly; token/cost currently incomplete | Low, but not a quality metric | Operational diagnostic |
| Reviewer Preference | Whether reviewers prefer system output to baseline | Product | Counterbalanced human comparison | Real reviewer study | Not yet | Medium if study design is biased | Future product validation |
| Review Time Reduction | Whether reviewers reach readiness faster | Product | Timed counterbalanced reviewer task | Real reviewer study | Not yet | High without real users | Future product validation |

## End-to-End Trace Coverage

This is the missing final-chain metric. Separate scores can look acceptable while the actual review chain breaks between
stages. A stricter final metric should ask:

```text
For each frozen GT requirement, did the system produce a complete, supported trace?
Requirement -> Correct Code Evidence -> Supported Review Focus
```

Recommended definition:

```text
End-to-End Trace Coverage =
  number of frozen GT requirements with at least one complete supported trace
  / number of frozen GT requirements
```

A GT requirement is covered only if all conditions hold:

| Gate | Required condition |
|---|---|
| Requirement gate | An output requirement claim matches the frozen explicit GT requirement, or the semantic channel matches a frozen code-derived constraint |
| Mapping gate | A mapping claim cites code evidence whose file/range corresponds to a GT mapping for that requirement |
| Support gate | The mapping claim's cited hunk semantically supports that requirement, not merely exists in the Diff |
| Focus gate | A Top Review Focus cites both the matched requirement evidence and matched code evidence |
| Quality gate | The focus is relevant and actionable under a calibrated human rubric |
| Anti-gaming gate | Extra generated requirements or focus items do not increase the denominator; Top Focus remains capped |

Strict version:

```text
Strict E2E Trace Coverage =
  GT requirements with a complete trace whose focus passes Grounding, Relevance, Specificity, and Actionability
  / all frozen GT requirements
```

This should become the main "does the system actually help review" metric, but it should not be implemented until the
support and focus-quality rubric is frozen. Otherwise it risks becoming another lexical proxy.

## Focus Quality Calibration Plan

Focus Quality should not be handed directly to an LLM Judge. The realistic MVP-grade protocol is:

| Step | Design |
|---|---|
| Sample | Draw 20-30 Review Focus items from existing real PR sessions, covering business L1, business L2, and maintenance cases |
| Human labels | Owner/human calibration labels only, unless independent professional reviewers participate |
| Rubric dimensions | Grounding, Relevance, Specificity, Actionability |
| Hard rule | A focus with failed Grounding cannot receive high Relevance, Specificity, or Actionability as a KPI item |
| Judge | Fixed model/version/prompt scores the same items without access to human labels |
| Agreement | Cohen's kappa for categorical pass/fail dimensions; weighted kappa or Spearman/Kendall rank correlation for ordinal scores |
| Acceptance | If agreement is weak, judge output remains diagnostic and cannot be used as a final KPI |
| Reporting | Call this "owner/human calibration" unless real reviewers are recruited |

Suggested rubric:

| Dimension | Pass condition | Fail condition |
|---|---|---|
| Grounding | Cites relevant requirement and code evidence that support the claim | Cites missing, irrelevant, or merely adjacent evidence |
| Relevance | Directly addresses the current PR's intended behavior or likely regression surface | Generic review advice or unrelated future speculation |
| Specificity | Names a concrete behavior, file, code path, or scenario | Broad question that could apply to many PRs |
| Actionability | Reviewer can perform a clear next check | Question is vague, rhetorical, or unactionable |

## Three Evidence Levels

### Level A: Deterministic / Ground-Truth Metrics

These are the only metrics suitable for current README/interview numeric claims:

| Metric | Status |
|---|---|
| Explicit Requirement Recall | Ready for business n=23; weak for maintenance n=11 |
| Mapping Precision, support-aware version | Current proxy exists; final KPI should tighten support semantics |
| Evidence Grounding / Unsupported Claim Rate | Current existence-level metric exists; final KPI should add relevance support |
| End-to-End Trace Coverage | Best final-chain metric, but design-only until support rubric is frozen |

### Level B: Human-Calibrated Quality Metrics

These can become strong product-quality evidence after a small calibration set:

| Metric | Status |
|---|---|
| Focus Relevance | Needs human rubric and judge agreement |
| Focus Specificity | Needs human rubric and judge agreement |
| Focus Actionability | Needs human rubric and judge agreement |
| Explicit Requirement Precision | Needs support labels or calibrated judge |

### Level C: Product / User Metrics

These cannot be claimed yet:

| Metric | Current status |
|---|---|
| Reviewer Preference | not yet validated |
| Review Time Reduction | not yet validated |
| Acceptance Rate / Saved Comments | not yet validated |
| Production false-positive rate | not yet validated |

## Final KPI Set for README / Resume / Interview

Keep the final public-facing metric set small:

| KPI | Why it belongs |
|---|---|
| Explicit Requirement Recall | Proves the system extracts author-stated business rules; current strongest number is 0.751 on business n=23 |
| Support-Aware Mapping Precision | Proves the system links requirements to code locations without treating all candidate evidence as model claims |
| Evidence-Supported Focus Rate, or inverse Unsupported Claim Rate | Proves top review questions are grounded in current requirement and code evidence |
| End-to-End Trace Coverage | Proves the whole product chain works, not just isolated Agents |
| Human-Calibrated Focus Quality | Proves reviewer-facing output is relevant, specific, and actionable after calibration |
| Schema / Trace Validity | Proves the system is auditable and reproducible; use as reliability evidence, not intelligence evidence |

Do not use these as final KPIs:

| Metric | Reason |
|---|---|
| Historical mixed Requirement Recall | Mixes explicit requirements and code-derived semantic constraints |
| Lexical Focus Recall@3 | Undercounts paraphrases and can reward keyword overlap |
| Search Space Reduction alone | Narrower context is not valuable if wrong |
| Raw number of generated requirements or focus items | More output can inflate apparent coverage |
| Uncalibrated LLM Judge score | Susceptible to bias and not yet tied to human judgment |
| Tool-call count | Mechanism evidence only; does not prove quality gain |

## Final Interview Answer

If an interviewer asks, "How do you prove this AI Code Review system is more reliable and valuable than a normal LLM
answer?", the honest answer is:

Current data can prove directional, auditable value in three areas. First, on the business-semantics benchmark, adding
real requirement context improves explicit requirement extraction from near zero in Diff-only to 0.751 in
Requirement+Diff, with L1 formal requirement cases at 0.773. Second, the system stores structured evidence and can
audit whether review focus items cite valid requirement and code evidence, which a normal one-shot LLM answer usually
does not guarantee. Third, the evaluation history found and corrected several metric mistakes, separating explicit
requirement extraction from harder code-derived semantic constraint discovery; this makes the evidence more credible
than a single flattering aggregate number.

Current data cannot yet prove that the system reduces real reviewer time, that tools improve mapping quality over a
no-tools baseline, or that Focus Quality is high under independent professional reviewer judgment. It also cannot claim
that the experimental semantic constraint module improves Risk Synthesis. Those are Level B/Level C validations, not
current KPI claims.

The strongest final positioning is therefore:

```text
PR Decision Assistant currently has evidence for better structured requirement extraction and auditable,
evidence-grounded review preparation on public PR benchmarks. It does not yet claim autonomous bug detection,
review approval, or measured reviewer time savings.
```
