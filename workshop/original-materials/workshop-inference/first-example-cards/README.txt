Build five one-page first-example cards plus participant pack and worked key.
Run with bundled Python containing reportlab/pypdf. Only output weights trained.
Exact softmax is shown by HTML; hand track deliberately uses attention shares
.04/.18/.78 -> h2.74, then rounded output probabilities .27/.61/.12. This matches
the agreed Step5 endpoint, not a claim of full-precision model training.

Five step-N.pdf files each contain one page; participant pack and key each5 pages.
Use first-example-calculator.html, not the 93-output inference calculator.
Step2 shows exact shares but paper uses .04/.18/.78; Step4 rounds to .27/.61/.12.
End weights .40002,.33286,-.13288 match the previous Step6 starting weights.

Introduction: start-here-model-building.pdf (one page).
Six-page packet: first-example-with-introduction.pdf. Existing5 cards unchanged.
Rebuild after cards: python3 build_overview.py using reportlab and pypdf.
