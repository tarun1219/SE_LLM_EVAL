# Measuring what a synthetic pilot would exclude

Run `python3 -m inference.representation` and `python3 -m inference.matched` in the repository root with Python 3.10 or later. The first command reproduces the primary panels. The second reads the archived draws directly and writes five CSVs and four LaTeX tables. Neither command invokes a model.

## What gets compared

There are nine local questions and twelve public questions with five models per question. All measures use neutral panels of fifteen responses with display positions mapped back to answer meanings. The primary local block begins at seed 2000 and the public block at 4000. Local B begins at 2015 on the same local run. It uses different draws on the same nine questions. Do not pool it as an independent survey.

A hit requires a unique model winner equal to the unique observed human favourite. A tie does not count. An omission is any supported option with no model selections. Its mass is the sum of the original human response shares of absent options. An omitted option is not a demographic group. All comparisons refer to the observed item histograms.

For each item, exact enumeration weights every possible subset histogram by the number of subsets producing it. The reference samples fifteen records without replacement. These records contribute to their own reference histogram. They provide a descriptive benchmark for the recorded answers.

## Outputs

- [Question-level probabilities](results/matched_items.csv) give `human_hit`, `human_both` and their ratio `conditional` for each question. The joint event is a hit with at least one omission.
- [Survey estimates](results/matched_summary.csv) give `synthetic` as omitted hits divided by hits. Here an omitted hit is a hit that drops an alternative. The column `natural` is the sum of human joint probabilities divided by the sum of human hit probabilities. The column `matched` averages the conditional human rates with weights equal to observed model hits per item. The equal-item columns weight each item with at least one hit equally. Gaps subtract the corresponding human comparator from the synthetic rate.
- [Model sensitivity](results/matched_models.csv) reports each model separately (only) and the remaining four after exclusion (drop). Both calculations rebuild the matched weights. Median and maximum omitted mass span all retained cells. [Question deletions](results/matched_deletions.csv) remove one entire item at a time.
- [Response requirements](results/matched_constructs.csv) give exploratory groups defined by wording in inference/matched.py. The two combined groups overlap the finer rows. Top-one credit permits ties and chance uses a random ranking. TV is total variation. The classification is post hoc, with no independent raters. All three public judgements concern AI.
- Mean mass includes every panel. Human mass uses exact human subsets. The iid comparator uses the same empirical shares with replacement. The columns model_10, model_20 and model_30 are the proportions of all panels omitting at least 10%, 20% and 30% of observed mass. Corresponding human columns use the same cutoffs on exact subsets. These descriptive cutoffs were selected after inspection.
- Low and high endpoints give the central 95% of 10,000 whole-question bootstrap gaps (seed 2817). Each sampled question retains all remaining models and paired human probabilities. The column no_hits counts resamples where conditional estimates are undefined. Only those conditional calculations exclude them. Empty values indicate undefined results. Rates and gaps in CSVs are proportions. The manuscript multiplies by 100. Question reweighting does not measure population uncertainty, new training runs or model sampling.

## Conditional severity and screening

Run python3 -m inference.screening after the main analysis. The severity file averages over unique hits including zero losses. Each human comparator conditions the exact subset distribution on a unique hit on the same item. Numeric suffixes give inclusive loss thresholds in percent. Values are fractions, with gap equal to model minus human. Deletions recompute the matched subset. Empty cells indicate no eligible hits.

The policies file averages over all panels. Rank rules retain ties at the boundary. Observed keeps all selected options. Union combines five panels and All retains the questionnaire. The last two sets repeat across model rows in policy_cells for pairing only. They constitute one decision per item. Subtract lost from one for retained support. The primary local block starts at 2000, Public at 4000 and Local B at 2015. Thresholds and rules are exploratory. No new survey was administered.

## Model subsets, budget matching and Pareto analysis

Run python3 -m inference.frontier. The subsets file averages over all groups of each size. The frontier file stores pooled top-one, top-two and any-observed rules for every group plus the unchanged questionnaire. Public start 4000 is the only public run, local 2015 is the second sensitivity block. Each mean weights items equally. Options is mean list length, support is retained human mass, winner is favourite inclusion, other is nonmodal recall, large is the proportion losing at least 20%, and worst is maximum loss. Random_same_size is expected support from drawing the same number of distinct options uniformly per question.

For observed unions the uniform and empirical columns use 15 draws per member with replacement. The latter knows the recorded proportions. Fixed columns instead allocate 15 archived draws across the whole subset without replacement within each member and average over balanced allocations. Uniform15 is the fixed-budget reference. These union-specific controls are empty for rank and unchanged rules. Front minimises mean list length while maximising mean retained support. Budget_front also minimises draw count. Ties survive unless another rule improves some objective without sacrificing another (tolerance 1e-12). Baseline expectations are comparators outside the candidate set. Subset results reuse data and cannot be counted as independent replications.
