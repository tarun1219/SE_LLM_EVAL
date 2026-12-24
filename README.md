# Do Language Models Preserve Response Diversity in Software Engineering Surveys?

Local research revision based on tarun1219/SE_LLM_EVAL at 57ae6c20c2d077e58ce0c99b26fbb79b3faa10ab. The companion package contains the analysis subset, source counts, model records, pilot, manuscript and generated outputs. Historical workflows are excluded from the package.

## Reproduce offline

From the package root with Python 3.10+ run

    python3 -m inference.run_statistics
    python3 -m inference.extension
    python3 -m unittest inference.test_reanalysis inference.test_extension

The first command regenerates five LaTeX tables and survey_items.csv and survey_summary.csv from the archives. The second regenerates effects.csv, reference_ranges.csv, pilot_summary.csv and two TikZ figures. Python standard library only. Build the manuscript with Tectonic from the paper directory using `tectonic paper_jss.tex`. First use may download class and font files.

## Interpretation

The authors report 48 participants in an anonymous form. The source contains 46 entries per item with a single blank on Q6. No responses are imputed. The experience field is unusable. Entropy uses observed sets and TV and JS pool invalid single-choice sets. A blank valid_tv indicates no valid records. The denominator for invalid_rate is 90. full_items requires all ten answers to pass. retained divides mean entropy by the matched human mean. excess_vs_split subtracts a descriptive human benchmark with different comparison sizes. Reference bounds are empirical order statistics 125 and 4875 of 5000 item draws. They do not quantify participant sampling uncertainty.

## Local pilot

The original results/persona.jsonl contains requests, model digest, Ollama version and outputs. The summary lists option counts in original order. The offline commands read this file without starting a model. For an independent run, use a fresh copy without the JSONL, start local Ollama with the specified Mistral build and run python3 -m inference.persona --run. Existing results are protected by exclusive creation. Seeds may behave differently across hardware and runtime versions. No human records enter prompts. The separate historical astra module is included as a dependency of the archived tests only.

## Before submission

Confirm recruitment and the reason for 24 absent entries if recoverable. Review the original notice for consent to research and data sharing, identifier collection, and institutional review or exemption. Check the historical study's publication status and overlap. Confirm the corresponding author, funding, competing interests, contributions, AI assistance disclosure and current journal instructions. Do not publish a new copy of source data without confirming reuse permissions.
