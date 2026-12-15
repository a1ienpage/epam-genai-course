# Second development iteration

The three predeclared thresholds failed the coverage guardrail: the best coverage was 91.67%, versus a 100% development baseline. In particular, a conversational application-cutoff query received uniformly negative raw logits. A universal score threshold is therefore unsafe for this model and corpus.

Before opening the held-out results, compare lower thresholds (-6, -9, -12) and unfiltered top-3 and top-4 cross-encoder ranking on the SAME development candidates. Top-3/top-4 preserve a minimum evidence budget even when score calibration differs between queries. Selection still maximises precision subject to the original coverage guardrail. Keep every failed trial. No corpus, labels or baseline changes are allowed.
