# Transformer-in-Paper workshop

The workshop connects a calculation on paper with the operations shown in The Next Word Lab. Participants start with the story “Once upon a time there was a little boy named Ben,” calculate an attention mixture, score possible next pieces and adjust three output weights. They then explore the tiny transformer, fine-tuning and the uveitis-adapted larger model.

## Run your own workshop

Open [Run Your Own Transformer-in-Paper Workshop: An Instructor’s Guide](instructor-guide/index.html). Download the repository and open the HTML file in a browser to use its interactive features.

The guide includes preparation checklists, printable participant cards, separate completed keys, calculators, a visual bridge, and 60-, 90- and 120-minute schedules. The paper materials and calculators work offline. Prepare the full application using the [Docker installation guide](../docs/installation.md) before introducing the Learning lab.

The instructor guide incorporates changes informed by the pilot workshop and participant feedback. The revised materials have not undergone a further participant evaluation.

## Materials

| Folder | Contents |
| --- | --- |
| [instructor-guide/](instructor-guide/index.html) | Practical guide, participant handouts, instructor keys, planning sheets and offline calculators |
| [original-materials/](original-materials/index.html) | Original workshop sources, including the five-page calculation workbook, full-story model card, inference example and visual bridge |
| [build/](build/README.txt) | Python generators, calculator sources and numerical examples used to produce the instructor kit |

The original-materials folder preserves the available pre-revision files; an exact file-by-file record of what was distributed at the pilot is not available. The [evaluation folder](../evaluation/README.md) contains the questionnaire and analysis scripts separately. A questionnaire is not required to teach the workshop.

## Rebuild the instructor kit

From the repository root:

```bash
python3 -m venv .venv-workshop
source .venv-workshop/bin/activate
python -m pip install -r workshop/build/requirements-build.txt

# Install Node.js 18 or later, then generate a separate copy.
python workshop/build/build_all.py --output-dir /tmp/next-word-workshop
```

Open `/tmp/next-word-workshop/index.html` and inspect the PDFs before printing. See the [build instructions](build/README.txt) for individual generators and font settings. The build uses the supplied numerical recordings; it does not run model training or inference.

## Credits

Our contributions are shared under [CC0](../LICENSE). The story retains the [TinyStories data terms](instructor-guide/references/UPSTREAM-DATA-LICENSE.txt). The [credits](instructor-guide/references/CREDITS.txt) acknowledge Transformer Explainer as the inspiration for the application’s final visual flow.
