BUILD THE INSTRUCTOR GUIDE AND TEACHING MATERIALS

From the repository root:
  python3 -m venv .venv-workshop
  source .venv-workshop/bin/activate
  python -m pip install -r workshop/build/requirements-build.txt

Install Node.js 18 or later and ensure node is on PATH. Then run:
  python workshop/build/build_all.py --output-dir /tmp/next-word-workshop

Open /tmp/next-word-workshop/index.html and inspect the PDFs before printing.
Omit --output-dir to regenerate workshop/instructor-guide/.

INPUTS
content/ holds teaching text, calculations, numerical test cases and measured
model recordings. inputs/ supplies calculator HTML, the teaching README,
invitation and story-data license. Model binaries and source articles are not
needed to build the teaching documents. The bridge uses supplied recordings;
rebuilding does not run a new model inference or source-corpus search.

GENERATORS
01 builds the manual and planning documents.
02 builds the participant cards and instructor keys.
03 builds the glossary and teaching references.
04 builds offline calculators and recorded examples from bundled inputs.
05 builds the file catalogue and 13-page participant packet.
06 checks page counts, links, arithmetic and JavaScript, then packages the ZIP.

Individual scripts accept WORKSHOP_OUTPUT_DIR and WORKSHOP_SOURCE_DIR; the
build_all.py entry point sets both. Build records and numerical checks are
written under build/content/ and build/qa/. The ZIP is an output of the build.

FONTS AND PRINT LAYOUT
Fonts prefer Arial, Liberation Sans or DejaVu Sans; Helvetica is the fallback.
Set WORKSHOP_FONT_DIR to use a particular Arial font family. Font changes can
affect line wrapping. The generators check layout bounds; inspect all pages
before distributing a newly built PDF.

TEACHING MATERIALS
The guide incorporates pilot feedback; revised materials have not undergone a
further participant evaluation. Original materials are kept separately under
workshop/original-materials/. The paper activity uses deliberately simplified
arithmetic; its mathematical limits are explained on the visual bridge.
