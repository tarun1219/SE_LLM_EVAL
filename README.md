# Do Synthetic Survey Panels Recover Developers' Preferred Answers?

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

The analytic sample is 46 recorded responses per item on an anonymous form, with a single blank on Q6. The original participation report gave 48. Aggregate records cannot verify unique identities or explain the difference. No responses are imputed. The experience field is unusable. Entropy uses observed sets and TV and JS pool invalid single-choice sets. A blank valid_tv indicates no valid records. The denominator for invalid_rate is 90. full_items requires all ten answers to pass. retained divides mean entropy by the matched human mean. excess_vs_split subtracts a descriptive human benchmark with different comparison sizes. Reference bounds are empirical order statistics 125 and 4875 of 5000 item draws. They do not quantify participant sampling uncertainty.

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

## Before submission

Confirm recruitment and the reason for 24 absent entries if recoverable. Review the original notice for consent to research and data sharing, identifier collection, and institutional review or exemption. Check the historical study's publication status and overlap. Confirm the corresponding author, funding, competing interests, contributions, AI assistance disclosure and current journal instructions. Do not publish a new copy of source data without confirming reuse permissions.
