# The Next Word Lab

The application connects the paper calculations to real language-model calculations. Learners inspect a tiny story model, adapt a copy using their own text, then compare a larger base model with its uveitis-adapted version.

## Use the application

1. Follow the [Docker installation guide](installation.md) and open the app in your browser.
2. Work through the **Learning lab**: story → text pieces → starting numbers → predictions → training checkpoints → saved model → new text.
3. In the **Fine-tune lab**, supply text and compare the adapted tiny model with the original.
4. In the **Larger model lab**, compare the tiny model, SmolLM2-360M base and uveitis-adapted model using the same sentence beginning.

The **Bigger picture**, **Glossary** and **References** pages provide scale comparisons, explanations and sources. These are sentence-completion exercises; specialist language does not establish factual accuracy.

## Guides and supporting files

- [Installation and use](installation.md): Docker setup, model download, saved files and troubleshooting.
- [AWS EC2 deployment](aws-deployment.md): shared workshop hosting on Ubuntu with Nginx password authentication.
- [Offline use](offline-use.md): reuse downloaded models without further downloads.
- [Architecture](architecture.md): how the paper exercise, tiny transformer and larger model relate.
- [Build from source](docker-build.md): prepare the runtime files, build the image and test it.
- [Model descriptions](../models/README.md): architecture, training data and adaptation settings.
- [Instructor guide](../workshop/instructor-guide/index.html): preparation, participant materials and workshop delivery.

The full app calculates on the computer hosting its Python server. The standalone paper calculators and recorded bridge are separate HTML resources that can be opened locally. The Docker app uses a shared instructor workspace: saved fine-tunes are shared, and larger-model requests run one at a time.
