# Lecture 5. Differential privacy (fictional sample notes)

Idea. The result of an analysis should barely change whether or not one person is in the dataset.

- Epsilon controls the privacy budget. Smaller epsilon means more noise and more privacy.
- Laplace mechanism. Add noise drawn from a Laplace distribution scaled to sensitivity divided by epsilon.
- Composition. Running several queries adds up the epsilons.

Open question for the study group. Why does a larger dataset need relatively less noise for the same epsilon?
