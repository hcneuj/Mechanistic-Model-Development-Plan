# Lotka-Volterra Testbed Model
---
## Overview
The following system is one of the testbed models we implemented our structured plan on. The model is a cyclic Lotka-Volterra system of ODEs with the following form:

```math
\begin{aligned}
        \dot{X}_1 = a_3 X_1 X_3 - a_2 X_1 X_2 - a_1 X_1, \\
        \dot{X}_2 = a_4 X_1 X_2 - a_6 X_2 X_3 - a_5 X_2, \\
        \dot{X}_3 = a_8 X_2 X_3 - a_7 X_1 X_3 - a_9 X_3,
\end{aligned}
```
Data was generated according to the above model using the following parameters:

$$
\begin{array}{|c|c|c|}
\hline
a_3 = 0.15 & a_4 = 0.11 & a_8 = 0.12 \\
\hline
a_2 = 0.16 & a_6 = 0.12 & a_7 = 0.04 \\
\hline
a_1 = 0.18 & a_5 = 0.02 & a_9 = 0.02 \\
\hline
\end{array}
$$

## Claude Code Prompt
Prompt: Prompt: Implement @Mechanistic_Model_Development_Plan.md on @PredPrey_data.csv. Known: Predator-Prey dynamics between three species. All three species are predators. Kinetics MUST be reproduced.

## Instructions
Upon activating Claude Code on your desktop in the directory containing the plan and data files, enter the above prompt.