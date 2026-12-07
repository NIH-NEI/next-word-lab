# How the calculations work

The workshop moves from a hand calculation to two real transformer models. The same broad sequence—represent text, combine visible information, score next pieces—is shown at increasing scale.

| Component | Numbers and processing | Workshop use |
| --- | --- | --- |
| Transformer-in-Paper | One chosen number per piece, shared query/key weights, one attention mix and adjustable output weights | Calculate the first example by hand and distinguish temporary results from saved weights |
| Tiny story transformer | 2,048 text pieces, 128 numbers per piece, 4 sequential layers, 4 heads per layer, 256-piece reading window; 1,088,256 parameters | Inspect actual training checkpoints, attention, saved arrays and sentence completion |
| SmolLM2-360M | 49,152 text pieces, 960 numbers per piece, 32 layers, 15 query heads sharing 5 key/value groups per layer; 361,821,120 base parameters | Compare general sentence completion before and after uveitis adaptation |

## Saved weights and temporary calculations

**Saved weights** are the adjustable numbers in the model file. During ordinary inference—using the model to extend text—they remain fixed. Each input produces temporary numerical patterns, attention shares and next-piece scores.

For example, the paper stretch **“Once upon a”** produces a temporary summary of **2.74**. That number is calculated for this input; it is not saved as a new model weight. Multiplying it by each candidate's output weight produces scores, and softmax converts those scores into next-piece probabilities.

Training adds another operation: compare the prediction with the actual next piece, calculate how the error changes with each adjustable number, then update the saved weights. Validation checks help select a saved checkpoint without changing its weights. The separate test passages are scored after selection.

## Layers and heads

Each attention head makes its own learned numerical transformations of the incoming patterns. It calculates matching scores, converts those into attention shares and uses them to mix visible value patterns. These shares describe contributions to a mixture, rather than probabilities that a statement is true.

In the tiny model, four heads work in parallel within each layer, producing **32 numbers each** (`128 ÷ 4`). Their outputs are combined and processed further before passing to the next layer. Four layers run in sequence. Intermediate layers pass number lists for the visible pieces; the final readout produces one score per possible next piece.

SmolLM2-360M uses **64 numbers per query head** (`960 ÷ 15`). Its 15 query heads share 5 key/value groups within each layer. The app uses the last **256 pieces** for its larger-model comparison, although the base model's native window is 8,192 pieces.

Softmax converts final scores into probabilities. At temperature 0 the app selects the highest-scoring piece; at a positive temperature it draws from the adjusted distribution. A random seed makes the draws repeatable; it does not establish factual accuracy.

## The paper model's limit

The first paper calculation compares three candidates. The full-story extension compares all 93 distinct pieces from the story. Probabilities from those different candidate lists cannot be compared directly.

In this exercise, every summary `h` is positive and a candidate's score is `h × output_weight`. Changing a positive `h` changes the scores but preserves their ranking at fixed output weights. The exercise demonstrates attention mixing and shared weight updates; it does not reproduce the real transformer's ability to change candidate rankings with different inputs or capture word order. The bridge introduces the real models' many signed values, position information and further processing.

## Application components

| Component | Implementation |
| --- | --- |
| Browser interface | HTML, CSS and JavaScript display the controls and numerical results |
| Python server | Runs tiny-model calculations and saves user-created fine-tunes |
| Larger-model worker | A persistent Transformers/PEFT subprocess loads one SmolLM2 base and enables or disables the uveitis adapter |
| Docker container | Provides the Python/CPU environment, tiny checkpoints and adapter |
| Persistent Docker volume | Stores the downloaded base and user-created tiny-model fine-tunes |

The browser sends input to the server; the full app is not a browser-only static site. The shared server does not provide isolated participant accounts, and larger-model requests are serialized. The paper calculators and recorded bridge can be used separately without a running model server.

See the [model descriptions](../models/README.md), [installation guide](installation.md) and [training recipes](../reproducibility/README.md) for details. Differences between models reflect their training data, architecture and computation as well as parameter count.
