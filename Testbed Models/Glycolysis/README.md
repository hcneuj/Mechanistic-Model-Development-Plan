# Glycolysis Testbed Model

## Overview
The following system is one of the testbed models we implemented our structured plan on. The model is a 7-metabolite glycolysis system of ODEs with the following form[^glyco_ref1], [^glyco_ref2]:

```math
\begin{aligned}
        \dot{S}_{1} &= J_{0} - v_{1}, \\
        \dot{S}_{2} &= 2 v_{1} - k_{2}  S_{2}  (N - S_{5}) - k_{6}  S_{2} S_{5}, \\
        \dot{S}_{3} &= k_{2} S_{2} (N - S_{5}) - k_{3} S_{3} (A - S_{6}), \\
        \dot{S}_{4} &= k_{3} S_{3} (A - S_{6}) - k_{4} S_{4} S_{5} - \kappa (S_{4} - S_{7}), \\
        \dot{S}_{5} &= k_{2} S_{2} (N - S_{5}) - k_{4} S_{4} S_{5} - k_{6} S_{2} S_{5}, \\
        \dot{S}_{6} &= -2 v_{1} + 2 k_{3} S_{3} (A - S_{6}) - k_{5} S_{6}, \\
        \dot{S}_{7} &= \psi \kappa (S_{4} - S_{7}) - k S_{7},
\end{aligned}
```
Data was generated according to the above model using the following parameters:

$$
\begin{array}{|c|c|}
\hline
J_{0} = 2.5 & A = 4.0 \\
\hline
k_{1} = 100.0 & k_{4} = 100.0 \\
\hline
K_{1} = 0.52 & k_{5} = 1.28 \\
\hline
q = 4 & k_{6} = 12.0 \\
\hline
k_{2} = 6.0 & \kappa = 13.0 \\
\hline
N = 1.0 & \psi = 0.1 \\
\hline
k_{3} = 16.0 & k = 1.8 \\
\hline
\end{array}
$$

## Claude Code Prompt
Implement @Mechanistic_Model_Development_Plan.md on @S1data.csv, @S2data.csv, @S3data.csv, @S4data.csv, @S5data.csv, @S6data.csv, and @S7data.csv. Known: Glycolysis reaction of seven metabolites. Kinetics MUST be reproduced.

## Instructions
Upon activating Claude Code on your desktop in the directory containing the plan and data files, enter the above prompt.

## References
[^glyco_ref1]: Wolf, J. & Heinrich, R. Effect of cellular interaction on glycolytic oscillations in yeast: a theoretical investigation. *Biochem. J.* **345**, 321–334 (2000). [DOI: 10.1042/bj3450321](http://dx.doi.org/10.1042/bj3450321).

[^glyco_ref2]: Ruoff, S., Christensen, M. K., Wolf, J. & Heinrich, R. Temperature dependency and temperature compensation in a model of yeast glycolytic oscillations. *Biophys. Chem.* **106**, 179–192 (2003). [DOI: 10.1016/S0301-4622(03)00191-1](https://doi.org/10.1016/S0301-4622(03)00191-1).