# What to borrow from community Jev projects

## Start with complete evidence, not aggressive pruning

[Lucix](https://github.com/anteloc/lucix/blob/HEAD/REPORT.md) reports 91–99% of needed text retained on its three task-labelled datasets, but only 84–99% of tasks kept *all* their needed evidence at its default cutoff. Those are upstream results, not Hermes results. The difference matters when one exception, second source or exact command changes the answer.

`evals/context-filter/regret.py` now reports complete-evidence rates for shortlist and selected candidates alongside passage counts and regret. Label all required evidence within the candidate pool before looking at scores. A single missing required passage makes that task incomplete. Tasks with no labelled needed evidence are excluded from this rate, not counted as successes. These rates are conditional on the supplied candidate pool, include incomplete screening unless separately filtered, and do not prove answer quality or justify a new cutoff. Use public/fixture documents for threshold comparisons, retain source IDs for recovery, and measure context cost separately. This does not change handoff or live filtering.

## Two patterns worth testing next

- [OneClip](https://github.com/janmm97/oneclip): extract measurable candidates locally, use explicit criteria to rank them, then hand a shortlist to the editor. For our media workflow, blind-review the shortlist for hook quality **and** whether a clip stands on its own. Rendering is a separate step; a high score is not permission to publish.
- [Samantha](https://github.com/theAfricanQuant/samantha_ai): a fast layer ranks source material before a generative model writes the exercise. For AutoEDU, evaluate material relevance at the learner’s level separately from lesson quality, with an offline fixture for demonstrations. Do not treat its reported latency as a Hermes measurement.

The other demos are narrower: [YouTube Guard](https://github.com/yoshi47/jev-youtube-guard) illustrates an uncertainty/failure policy for a reversible consumer nudge, not for authorization or safety gates. [Chosn](https://github.com/jedzqer/chosn) distinguishes binary, exclusive and independent choices, which is useful when designing a Jev question; option scores are not evidence of calibration or authority to act.
