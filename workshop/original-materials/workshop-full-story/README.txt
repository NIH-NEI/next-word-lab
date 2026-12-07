Reproduce the fixed-attention scalar teaching-model training and printouts.
Run with bundled Python containing reportlab and pypdf. No downloads or app edits.
Data: exact example_story.txt from previous workspace. Tokenization matches earlier
paper tasks (case-sensitive words/contractions and individual punctuation).
Window<=3, stride1, source order, batch1, 1 pass, learning_rate=.1. Token values
and Q/K/V frozen; output weights alone receive exact softmax cross-entropy SGD.
All93 outputs present from initialization, unlike earlier three-candidate example.
Seed42; arbitrary piece scalars1..5, with classroom token overrides. Initial output
weights uniform(-.1,.1), overrides time .2, little .5, store -.1. Float64, no bias.
Attention uses exact softmax; printed earlier .04/.18/.78 shares were rounded.

Open index.html for PDFs and inference calculator.
Model-final.json contains numerical parameters, not saved rows per stretch.
Training-record.json stores the full audit including temporary values; it is
not part of the model needed for inference. Initial model settings identify
the planned experiment; only final model has completed its 164 updates.
