# Can Synthetic Survey Panels Recover Disagreement About Software Engineering Decisions?

[Anonymous ESEM draft](paper/paper_esem.pdf) · [Study design](paper/controlled.tex) · [Replication results](results/replication_summary.csv) · [Held-out comparison](results/heldout_summary.csv)

The ESEM version extends the [previous journal draft](paper/paper_jss.pdf) with a separate five-model replication, rotated answer positions and exact reference distributions. The two manuscripts describe overlapping work. The older draft remains for provenance.

## Reproduce offline

From the package root with Python 3.10+ run

    python3 -m inference.run_statistics
    python3 -m inference.extension
    python3 -m inference.benchmarks
    python3 -m unittest inference.test_reanalysis inference.test_extension inference.test_benchmarks

The first command regenerates five LaTeX tables and survey_items.csv and survey_summary.csv from the archives. The second regenerates effects.csv, reference_ranges.csv, pilot_summary.csv and two TikZ figures. The third command validates the complete replication, then produces the baselines, model summaries, held-out comparisons and role contrast plot. Analysis uses the Python standard library.

For the conference PDF, copy the [Dagstuhl LIPIcs v2021.1.3 author files](https://submission.dagstuhl.de/styles/download-tag/lipics/v2021.1.3/authors/zip) into a temporary copy of paper/ and run tectonic paper_esem.tex there. First use may download fonts and packages. The draft follows the [2026 technical-track guidance](https://conf.researchr.org/track/eseiw-2026/eseiw-2026-esem---technical-track) pending the next call.

Build the anonymous supplement with python3 -m inference.review_package review.zip and run the offline commands inside a clean extraction. The supplement collapses demographic rows into answer counts. Do not use this author-identifying repository URL as an anonymous submission link.

## Counterbalanced replication

Each of five instruction models answers the nine single-choice questions in three conditions (neutral, child and engineer), with 30 seed settings per cell. The 4,050 outputs are separate from the 180 pilot generations and the 1,320 archived responses. The controlled run uses Ollama 0.24.0, Q4_K_M weights, 512 context tokens, temperature 0.7, a four-token output cap and constrained integer positions. See inference/replicate.py for exact tags, prompts and schedule. Only the two role conditions add an instruction to adopt a persona. Each response records the model digest, seed, position order, stripped output, termination reason and mapped answer. A valid displayed position is scored even when termination is by length. The uncapped_TV column repeats the comparison after removing these outputs and renormalising within questions.

For a fresh run, use a separate working copy without results/replication.jsonl, install the exact model builds in local Ollama, and run python3 -m inference.replicate --run. The default command without --run only counts requests. Use REPLICATION_PORT for a separate local endpoint. Existing records are skipped when resuming. Hardware and runtime changes may affect generations. The smaller Llama 3.2 build replaced a contemplated 13B model because of local memory constraints. No hosted API was used for this replication.

The baselines file contains exact expectations at 10 and 30 draws, plus a deterministic first-position control at 30. The model summaries average over the same nine items. The delta column subtracts neutral TV. The loo bounds omit one question at a time. The low10 and high10 columns give the central 95% range across 2,000 shared ten-seed subsets. For heldout_items, training rules use 30 human records, then score against the 16 remaining records per question. All feasible test histograms are weighted by their multivariate hypergeometric probabilities. Held-out subsets are disjoint within an item only.


## Interpretation

The analytic sample is 46 recorded responses per item on an anonymous form, with a single blank on Q6. The original participation report gave 48. Aggregate records cannot verify unique identities or explain the difference. No responses are imputed. The experience field is unusable. Entropy uses observed sets and TV and JS pool invalid single-choice sets. A blank valid_tv indicates no valid records. The denominator for invalid_rate is 90. full_items requires all ten answers to pass. retained divides mean entropy by the matched human mean. excess_vs_split subtracts a descriptive human benchmark with different comparison sizes. Reference bounds are empirical order statistics 125 and 4875 of 5000 item draws. They do not quantify participant sampling uncertainty.

## Local pilot

The original results/persona.jsonl contains requests, model digest, Ollama version and outputs. The summary lists option counts in original order. The offline commands read this file without starting a model. For an independent run, use a fresh copy without the JSONL, start local Ollama with the specified Mistral build and run python3 -m inference.persona --run. Existing results are protected by exclusive creation. Seeds may behave differently across hardware and runtime versions. No human records enter prompts. The separate historical astra module is included as a dependency of the archived tests only.

## Before submission

Confirm recruitment and the reason for 24 absent entries if recoverable. Review the original notice for consent to research and data sharing, identifier collection, and institutional review or exemption. Check the historical study's publication status and overlap. Confirm the corresponding author, funding, competing interests, contributions, AI assistance disclosure and current journal instructions. Do not publish a new copy of source data without confirming reuse permissions.
