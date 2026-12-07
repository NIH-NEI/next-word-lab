Step 6 calculation sheet — 2026-11-09

Open step-6-worksheet.html; fill on screen or print A4 portrait at 100%,
with browser headers/footers off. Compact print styling targets one page.
step-6-instructor-key.html has the completed values in the same layout.
Reproduce: python3 build_sheet.py. answers.json records numerical verification.

Continues the three-candidate scalar attention/output-weight exercise from chat,
NOT the older tally-row tutorial. It begins with saved weights after Step 5.
Fixed token values: there1, was2, a3; Q1, K0.5; V copies token numbers.
Attention uses explicitly rounded .04/.18/.78, so h=2.74.
Output softmax and SGD calculations then use full precision; learning rate .1.
Only output weights change. Real models have more components and candidates.

Verified: exact output weights match the Step 6 worked example. Learner fields
start blank; key fields are prefilled. Browser screen layout inspected.
Browser print-preview command timed out, so printed pagination is not verified.
