"""Build a named journal or anonymous conference ZIP without participant demographics."""

import csv
import io
import sys
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from .reanalyse import PRIMARY, ROOT

GUIDE = """# Reproducing the survey comparisons

Use Python 3.10 or later in the unpacked root. No inference or network calls are required.

    python3 -m inference.run_statistics
    python3 -m inference.extension
    python3 -m inference.benchmarks
    python3 -m inference.fidelity
    python3 -m inference.robustness
    python3 -m unittest inference.test_reanalysis inference.test_extension inference.test_benchmarks inference.test_fidelity inference.test_robustness

The public validation derives item counts from the 2024 Stack Overflow Developer Survey
(https://github.com/StackExchange/Survey/tree/main/packages/archive/2024).
The released public count extract is shared under ODbL 1.0
(https://opendatacommons.org/licenses/odbl/1-0/).
To rebuild from the official results.csv and schema.csv use
python3 -m inference.public_survey /path/to/results.csv /path/to/schema.csv.
No individual records from the public survey are included. The public validation,
paired rotations and wording checks are in results/followup.jsonl. Prompt reconstruction
uses inference/followup.py. No generation is required for review.

The local survey input groups identical answers to each question and removes demographic fields.
The count includes the empty response on item 6. The released file cannot establish participant
linkage. The profile files contain synthetic profiles only. For the controlled runs, persona.jsonl
contains pilot requests, while replication.jsonl stores seeds, permutations, model digests and
raw position codes. The request builder in replicate.py reconstructs each prompt. Regeneration
of the measures reads the recorded answers and does not require access to any provider.

To build the PDF, place the official LIPIcs author files v2021.1.3 in paper/ and run
tectonic paper_esem.tex in that directory. The first build may download packages.
The supplied tables and plots are reproducible from the commands above. Interpret the
quantile columns as finite-sample sensitivity summaries conditional on the observed counts.
"""


def aggregate():
    with (ROOT / "Datasets/survey_responses.csv").open() as f:
        counts = Counter()
        for row in csv.DictReader(f):
            counts[row["Question"], row["Option"]] += int(row["Count"])
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["Question", "Option", "Count"])
    writer.writerows((q, a, n) for (q, a), n in counts.items())
    return out.getvalue()


def build(filename, journal=False):
    modules = "__init__ astra reanalyse run_questionnaire run_statistics tables test_reanalysis persona extension test_extension replicate benchmarks holdout test_benchmarks followup public_survey fidelity test_fidelity robustness test_robustness"
    files = ["inference/" + n + ".py" for n in modules.split()]
    files += ["LLM_Responses/" + slug + "_responses.csv" for slug in PRIMARY.values()]
    files += [
        "LLM_Responses/" + slug + "_metadata.json"
        for slug in list(PRIMARY.values())[2:]
    ]
    files += [
        "results/" + n + ".csv"
        for n in [
            "survey_items",
            "survey_summary",
            "effects",
            "reference_ranges",
            "pilot_summary",
            "baselines",
            "heldout_items",
            "heldout_summary",
            "replication_items",
            "replication_summary",
            "decision_items",
            "decision_summary",
            "paired_rotation",
            "neutral15",
            "human_modes",
            "wording_items",
            "wording_summary",
            "public_categories",
            "public_omissions",
            "item_uncertainty",
        ]
    ]
    files += [
        "results/followup.jsonl",
        "results/stackoverflow_2024.json",
        "results/persona.jsonl",
        "results/replication.jsonl",
        "paper/esem.bib",
    ]
    sources = "paper_esem compliance items primary prompt sensitivity ranges heat pilot pilot_rows controlled baselines contrasts replication replication_result holdout_result abstract_result closing_result decision fidelity public_items external_result rotation_result wording wording_result robustness deletion strata"
    files += ["paper/" + n + ".tex" for n in sources.split()]
    guide = GUIDE
    if journal:
        guide = (
            GUIDE.split("To build the PDF")[0]
            + """
For the AI and Ethics manuscript, also run
    python3 -m inference.representation
    python3 -m inference.matched
    python3 -m inference.screening
    python3 -m inference.frontier
    python3 -m unittest inference.test_representation inference.test_matched inference.test_screening inference.test_frontier

The matched_* outputs describe weighting and sensitivity checks in RQ6.
See RQ6.md for definitions and limitations.
Build paper/paper_ethics.tex with Springer Nature sn-jnl.cls and
sn-mathphys-num.bst in the paper directory. Run tectonic paper_ethics.tex there.
This is a named manuscript. Human research permissions need author confirmation.
"""
        )
        files.remove("paper/paper_esem.tex")
        files.extend(
            [
                "inference/representation.py",
                "inference/test_representation.py",
                "inference/matched.py",
                "inference/test_matched.py",
                "inference/screening.py",
                "inference/test_screening.py",
                "paper/screening.tex",
                "paper/frontier.tex",
                "paper/frontier_plot.tex",
                "inference/frontier.py",
                "inference/test_frontier.py",
                "results/frontier.csv",
                "results/subsets.csv",
                "results/severity.csv",
                "results/policies.csv",
                "results/policy_cells.csv",
                "RQ6.md",
                "paper/ethics.bib",
            ]
        )
        files.extend(
            "paper/" + n + ".tex"
            for n in (
                "paper_ethics",
                "legitimacy",
                "omission",
                "ethics_foundations",
                "representation_plot",
                "archive_detail",
                "conditional",
                "participation",
                "matched_influence",
                "matched_weighting",
                "matched_tail",
                "matched_types",
            )
        )
        files.extend(
            "results/representation_" + n + ".csv"
            for n in ("cells", "summary", "options")
        )
        files.extend(
            "results/matched_" + n + ".csv"
            for n in ("constructs", "deletions", "items", "models", "summary")
        )
    with ZipFile(filename, "w") as z:

        def put(name, data):
            info = ZipInfo(name)
            z.writestr(info, data, compress_type=ZIP_DEFLATED)

        put("README.md", guide)
        put("Datasets/survey_responses.csv", aggregate())
        for name in files:
            data = (ROOT / name).read_bytes()
            if name == "inference/run_questionnaire.py":
                data = data.replace(b"/path/to/SE_LLM_EVAL", b"/path/to/review")
            put(name, data)


if __name__ == "__main__":
    build(Path(sys.argv[1]), journal="--journal" in sys.argv[2:])
