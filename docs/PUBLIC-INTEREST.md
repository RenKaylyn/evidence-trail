# Would this improve research?

**Recommendation** · Test a narrow workflow with systematic reviewers, medical librarians and guideline editors. Share reproducible software with fictional examples once approved for release. Keep case notes private during validation.

The decision we want to improve is whether an editor should request an updated estimate, check a specific assertion, or close a citation alert with reasons. The benefit would be faster, more accurate corrections and less wasted effort pursuing unrelated citations. A public list of supposedly compromised papers could falsely stigmatize researchers, especially those who challenged a finding or used a corrected edition.

## Independent evidence of need

- [A 2025 JAMA Internal Medicine study](https://jamanetwork.com/journals/jamainternalmedicine/fullarticle/2831911) reran 166 meta-analyses drawn from a selected set of reviews involving retracted studies. Statistical significance changed in 18. The revised point estimate in 160 fell within the original confidence interval. These measures answer different questions. Neither measures harm to patients or the prevalence of unreliable science.
- [Cochrane](https://www.cochrane.org/about-us/news/cochrane-strengthens-systems-manage-retracted-publications-its-published-reviews) maintains processes for checking a retraction against included studies in reviews. [SaneCite](https://sanecite.com/lists) already traces uses of retracted research with passages, including indirect uses. [Correction Reach](https://www.mdpi.com/2304-6775/14/4/78) studies how to check reliance at the level of an assertion. These efforts provide useful comparisons. Novelty and actual demand for this project remain open questions.
- The proposed contribution is a reproducible local record that links an exact outcome to its publication version and a check of how much the estimate changes. It should show where the evidence for a link stops. First ask practitioners whether an existing tool can already meet the need.

## What qualifies as evidence?

| Question | Evidence to record | What remains uncertain |
| --- | --- | --- |
| What happened to the original? | Dated publisher notice or explicitly provisional concern, original and amended versions, affected table or finding | Intent and the reliability of other outcomes |
| How was it used? | Named claim and location, citation in context, table or figure, which edition was available | Whether a general mention affected the analysis |
| Did numbers enter an analysis? | Match the study ID and outcome to an included row, extracted value or analysis input | A methods citation or study list alone cannot establish pooling |
| How large was its contribution? | Model, outcome, weight and denominator, units, any repeated or dependent data | Statistical weight cannot measure a fraction of a paper that is wrong |
| Would removal change anything? | Published correction or justified reanalysis with and without affected inputs, intervals, threshold and interpretation | Multiple simultaneous removals cannot isolate one study |
| Does the next paper rely on that result? | Specific matching claim, edition and source locator for both links | A different endpoint or a correction can end the path |

Record one primary citation use in the review ledger. For multiple outcomes retain a separate entry in the private claim file for each one. Treat explicit exclusion, reported removal, critique, general context and numerical inclusion separately. Record uncertainty wherever the evidence stops. Never multiply weights or assign a percentage of responsibility down a chain.

## Pilot design

These are **proposed criteria**, not measured results.

1. Interview at least three potential users from two organizations. Ask them to demonstrate a real decision and how long it takes. Stop or adapt an existing tool if they cannot identify an unmet decision.
2. Write the protocol before looking at model output. Start with confirmed retractions and amendments. Reserve unconfirmed concerns for a separate private evaluation. Assemble a held-out set of 100 citation and outcome pairs spread across unrelated originating studies, including corrections, critical citations, grouped references and genuinely missing text. Separate model development and evaluation by original study. Keep a random sample for workload estimates and report any enriched positive examples separately.
3. Two independent qualified readers label the same material without model suggestions. A third resolves disagreements. Retain exact locators, versions, rationale and unresolved cases. Test access failures separately from reasoning failures. Keep the initial exploratory set out of the final accuracy test.
4. Compare ordinary manual review with assisted review on matched cases, randomizing assignments so a reviewer never sees the same case in both conditions. Measure median time to a correct documented decision, missed reuse, false alarms, abstention, coverage, agreement, evidence accuracy and changes over repeated runs. Report counts and uncertainty by source family. Treat sparse results as inconclusive.
5. As initial targets seek at least 25% lower median review time and no more missed material uses than manual review. Audit every claim of numerical reuse and every alleged effect on a conclusion. Require source verification before any action. Investigate any unsupported escalation and revise the workflow. A small successful pilot justifies a larger replication. It cannot certify general accuracy.

## Scaling to a larger collection

Build the complete inventory first. Record every retrieval attempt, unavailable item and unsupported format. For each starting finding check the direct links, then prioritize downstream papers where the same claim could plausibly appear. Review a random sample of deprioritized links to catch mistakes. Avoid declaring entire branches unaffected from a single negative passage. Deduplicate works while preserving multiple parents. Track different versions and re-run affected links when corrected material becomes available.

The current software implements collection, task preparation, optional proposals, a read-only ledger and a limited numerical check. Before bulk use, add persistent per-claim reviews, multiple reader decisions, version identities, resumable retrieval and error logging, licensed full-text connectors, and a reproducible independent evaluation. A comprehensive audit also needs access to tables, supplements and material outside the citation index. Some dependencies will remain unknowable.
