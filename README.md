# Which preferences do large language models miss? The ethics of synthetic participation in software engineering surveys

Tarun Tiwari (Palo Alto Networks), Aryaman Bahukhandi (Intuit), Sourin Chakrabarti (Meta, Menlo Park) and Radhika Gupta (Microsoft). Aryaman, Sourin and Radhika contributed equally and share second authorship.

[AI and Ethics manuscript](paper/paper_ethics.pdf) · [Springer source](paper/paper_ethics.tex) · [Representation results](results/representation_summary.csv) · [Ethical analysis](paper/legitimacy.tex)

The journal draft extends the same underlying ESEM study. These are overlapping manuscripts. RQ6 and RQ7 are exploratory extensions. No new human participants or model runs were added for them.

[Matched questions and model deletion](RQ6.md) · [Statistical summary](results/matched_summary.csv) · [Response requirements](results/matched_constructs.csv) · [Model influence](results/matched_models.csv)

Among panels with a unique match, 5 of 14 local and 4 of 16 public panels omitted a human-supported alternative. The hit-matched human comparisons are 28.86% and 24.49%. The direction depends on weighting and model choice. The largest omission in the primary analysis involved 64% of answers on AIComplex. It was specific to one of the five tested models.

[Conditional severity](results/severity.csv) · [Five screening policies](results/policies.csv) · [AI adoption case](paper/legitimacy.tex)

Only one of 30 unique matches lost at least 20% of human support. The top-two screen lost roughly 30% on average across all panels, including misses. Pooling selected options across five models retained every original option in the primary comparison.

[All model subsets](results/subsets.csv) · [Coverage and efficiency frontier](results/frontier.csv) · [Analysis and figure](paper/frontier.tex)

All 31 nonempty model groups are scored per instrument. With 15 draws shared across five models the expected share of public responses retained is 97.93%, compared with 98.40% under uniform draws. This measures inclusion of alternatives, not agreement with their frequencies.

## Reproducing the AI and Ethics extension

Run the offline analyses below and then run these commands in the repository root with Python 3.10 or later.

    python3 -m inference.representation
    python3 -m inference.matched
    python3 -m inference.screening
    python3 -m inference.frontier
    python3 -m unittest discover -s inference -t .
    python3 -m inference.review_package journal.zip --journal
    python3 -m inference.journal_source source.zip

The source ZIP contains one main.tex and a combined references.bib. Use them in a Springer Nature template project with sn-jnl.cls and sn-mathphys-num.bst. All figures and tables are embedded in the LaTeX. The manuscript uses the named byline and has no assigned corresponding author yet.

The named journal ZIP contains aggregate local answers, public item counts, model records, source, tests and tables. Extract it separately. For the journal PDF place sn-jnl.cls and sn-mathphys-num.bst from the [Springer Nature template](https://www.springernature.com/gp/authors/campaigns/latex-author-support) in paper/ and run `tectonic --reruns 3 paper_ethics.tex` there. The checked build used [this template mirror](https://github.com/DanySK/template-latex-springer-nature-sn-jnl). The ZIP without --journal remains for ESEM.

- [Options](results/representation_options.csv) use original one-based indices. Change is synthetic minus human share. Missing weights each absent option by its human share.
- [Cells](results/representation_cells.csv) contain the first 15 neutral draws per model and item summarised as proportions or indicators. Recall excludes the human winner. A reversal requires two conflicting strict majorities. The fc70, fc80 and fc90 flags require no human majority and at least the indicated synthetic percentage. Human columns are exact expectations under sampling without replacement.
- [Summary](results/representation_summary.csv) reports equal-item means, event counts, conditional omissions, extremes after dropping one item and bootstrap bounds for excess omitted share. Each resample keeps all models on each question together. Rates are fractions in the file. The figure is generated from these data. The RQ7 safeguards are proposals, not tested intervention outcomes.

## Earlier versions

[Anonymous ESEM draft](paper/paper_esem.pdf) · [Study design](paper/controlled.tex) · [Replication results](results/replication_summary.csv) · [Held-out comparison](results/heldout_summary.csv)

[RQ5 decision scores](results/decision_summary.csv) · [Public item counts](results/stackoverflow_2024.json) · [Wording checks](results/wording_summary.csv)

The ESEM version extends the [previous journal draft](paper/paper_jss.pdf) with a separate five-model replication, rotated answer positions and exact reference distributions. The two manuscripts describe overlapping work. The older draft remains for provenance.

## Reproduce offline

From the package root with Python 3.10+ run

    python3 -m inference.run_statistics
    python3 -m inference.extension
    python3 -m inference.benchmarks
    python3 -m inference.fidelity
    python3 -m inference.robustness
    python3 -m unittest inference.test_reanalysis inference.test_extension inference.test_benchmarks inference.test_fidelity inference.test_robustness

The first command regenerates five LaTeX tables and survey_items.csv and survey_summary.csv from the archives. The second regenerates effects.csv, reference_ranges.csv, pilot_summary.csv and two TikZ figures. The third command validates the complete replication, then produces the baselines, model summaries, held-out comparisons and role contrast plot. The fourth command reproduces RQ5 and the follow-up tables. The fifth command recalculates question deletion, category summaries and paired bootstrap ranges. Analysis uses the Python standard library.

For the conference PDF, copy the [Dagstuhl LIPIcs v2021.1.3 author files](https://submission.dagstuhl.de/styles/download-tag/lipics/v2021.1.3/authors/zip) into a temporary copy of paper/ and run tectonic paper_esem.tex there. First use may download fonts and packages. The draft follows the [2026 technical-track guidance](https://conf.researchr.org/track/eseiw-2026/eseiw-2026-esem---technical-track) pending the next call.

Build the anonymous supplement with python3 -m inference.review_package review.zip and run the offline commands inside a clean extraction. The supplement collapses demographic rows into answer counts. Do not use this author-identifying repository URL as an anonymous submission link.

## Robustness of the main findings

[Question and category omissions](results/public_omissions.csv) · [Category scores](results/public_categories.csv) · [Uncertainty ranges](results/item_uncertainty.csv)

The sensitivity comparisons use neutral prompts and fifteen draws. The gap is model TV minus always-first TV. Negative gaps favour the model. Each public omission uses identical retained questions for every model and baseline. The five groups are exploratory, with field assignments listed in public_categories.csv. Removing both technology-choice items changes mean top-choice credit from 0.353 to 0.237 against 0.267 expected for a random ranking on the remaining ten questions.

The bootstrap samples questions as whole blocks 10,000 times per instrument (seeds 956 and 957). Models, rotations, human counts and seeds stay paired. The endpoints are the 250th and 9,750th sorted values. The rotation contrast uses twelve seed pairs per local item. These are sensitivity ranges conditional on the instruments, not population estimates. The checks use existing data only.

## Counterbalanced replication

Each of five instruction models answers the nine single-choice questions in three conditions (neutral, child and engineer), with 30 seed settings per cell. The 4,050 outputs are separate from the 180 pilot generations and the 1,320 archived responses. The controlled run uses Ollama 0.24.0, Q4_K_M weights, 512 context tokens, temperature 0.7, a four-token output cap and constrained integer positions. See inference/replicate.py for exact tags, prompts and schedule. Only the two role conditions add an instruction to adopt a persona. Each response records the model digest, seed, position order, stripped output, termination reason and mapped answer. A valid displayed position is scored even when termination is by length. The uncapped_TV column repeats the comparison after removing these outputs and renormalising within questions.

For a fresh run, use a separate working copy without results/replication.jsonl, install the exact model builds in local Ollama, and run python3 -m inference.replicate --run. The default command without --run only counts requests. Use REPLICATION_PORT for a separate local endpoint. Existing records are skipped when resuming. Hardware and runtime changes may affect generations. The smaller Llama 3.2 build replaced a contemplated 13B model because of local memory constraints. No hosted API was used for this replication.

The baselines file contains exact expectations at 10 and 30 draws, plus a deterministic first-position control at 30. The model summaries average over the same nine items. The delta column subtracts neutral TV. The loo bounds omit one question at a time. The low10 and high10 columns give the central 95% range across 2,000 shared ten-seed subsets. For heldout_items, training rules use 30 human records, then score against the 16 remaining records per question. All feasible test histograms are weighted by their multivariate hypergeometric probabilities. Held-out subsets are disjoint within an item only.


## Interpretation

The analytic sample is 46 recorded responses per item on an anonymous form, with a single blank on Q6. The original participation report gave 48. Aggregate records cannot verify unique identities or explain the difference. No responses are imputed. The current file excludes demographic columns and write-in text. Entropy uses observed sets and TV and JS pool invalid single-choice sets. A blank valid_tv indicates no valid records. The denominator for invalid_rate is 90. full_items requires all ten answers to pass. retained divides mean entropy by the matched human mean. excess_vs_split subtracts a descriptive human benchmark with different comparison sizes. Reference bounds are empirical order statistics 125 and 4875 of 5000 item draws. They do not quantify participant sampling uncertainty.

## Decision recovery and independent survey validation

We use the [Stack Overflow Developer Survey 2024](https://survey.stackoverflow.co/2024/methodology), including the [official results and schema](https://github.com/StackExchange/Survey/tree/main/packages/archive/2024). Stack Overflow retains ownership. The derived public item database is shared under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/). We retain question wording and per-option counts only. The input files are Git LFS objects. Download the full files, then verify and reproduce the extract with

    python3 -m inference.public_survey /path/to/results.csv /path/to/schema.csv

The script checks SHA-256 digests before reading the data. All SAVR items with 3–5 nonmissing released choices except the MainBranch screener were retained. Denominators were spot-checked against the official [AI](https://survey.stackoverflow.co/2024/ai) and [Professional Developers](https://survey.stackoverflow.co/2024/professional-developers) reports. Response subsets differ by item. Local respondents and Stack Overflow respondents are never pooled. Public results may have been seen during pretraining.

The follow-up file contains 900 neutral answers on the public survey, 540 local shifted-order draws, and 1,296 local wording variants. The first twelve neutral seeds are paired with new draws that move each option one slot left. Wording checks use those same seeds and the unshifted orders on Llama 3.2 1B, Qwen2.5 0.5B and SmolLM2 360M. For a fresh run, use a separate copy retaining replication.jsonl but without followup.jsonl. The command python3 -m inference.followup --run checks model digests and resumes existing jobs. Offline analysis never starts a model.

- decision_items.csv records counts, strict unique matches, ties, top-k credit, Kendall tau-b, majority reversals, and TV. Each cell has equal weight in the corresponding decision_summary.csv rows. Ties use uniform tie-breaking. A reversal requires a different strict majority. A constant ranking has undefined tau-b.
- paired_rotation.csv distinguishes identical positions from identical underlying options and compares to other seeds with the same shifted ordering. position_TV crosses all positions with all displayed orders within a cell. This descriptive distribution removes dependence between order and choice of position.
- neutral15.csv restricts the local comparison to 15 neutral draws. human_modes.csv enumerates exact probabilities of recovering each observed human mode within the same sample. Neither column represents uncertainty across participant populations.
- wording_items.csv and wording_summary.csv score the seven matched prompt conditions at 12 draws per item. Model details and dates are in the generation files. All new analyses are exploratory.

## Local pilot

The original results/persona.jsonl contains requests, model digest, Ollama version and outputs. The summary lists option counts in original order. The offline commands read this file without starting a model. For an independent run, use a fresh copy without the JSONL, start local Ollama with the specified Mistral build and run python3 -m inference.persona --run. Existing results are protected by exclusive creation. Seeds may behave differently across hardware and runtime versions. No human records enter prompts. The separate historical astra module is included as a dependency of the archived tests only.

## Privacy and historical compatibility

The current [local survey input](Datasets/survey_responses.csv) contains only standardised question, answer and count columns. Rows are unique item–answer combinations. Use Count for every analysis. This preserves all scored histograms and the single blank. The old file contained 314 demographic breakdown rows including 199 counts of one. Prior commits and independent copies may still contain those breakdowns. Removing columns from this revision cannot retroactively restrict access or determine permission to share. Review historical access separately. Avoid releasing more detailed data without evidence of permission.

Demographic fields on synthetic profiles describe prompts. They do not describe survey participants. Historical demographic comparisons require fields excluded from the minimised file. Use the offline commands above for this manuscript. Older draft PDFs and notebooks describe earlier analyses.

## Before submission

Verify recruitment and the difference between the early estimate of 48 and the 46 recorded answers per item if recoverable. The organiser reports consent recorded through the anonymous form. Review the original notice for consent to research and data sharing, identifier collection, and institutional review or exemption. Check the historical study's publication status and overlap. Confirm the corresponding author, funding, competing interests, contributions, AI assistance disclosure and current journal instructions. Do not publish a new copy of source data without confirming reuse permissions.
