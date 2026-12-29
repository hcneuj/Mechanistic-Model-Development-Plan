# Model Development via Agentic AI
---
## Overview
The main files required to implement our structured plan are `Mechanistic_Model_Development_Plan.md`, `RUN_PLAN_TEMPLATE.md`, and `odeBLP_MAIN.py`. Each 

`Mechanistic_Model_Development_Plan.md`: This is the primary file which contains the protocol the agent must follow. It direct the agent via a total of seven distinct phases, with each phase containing specific instructions and goals in order to accomplish the overall task of developing a mechanistic model.

`RUN_PLAN_TEMPLATE.md`: This markdown file provides instructions for generating the inner plan that directs the agent to refer back to `Mechanistic_Model_Development_Plan.md`, as well as record what is being modeled, where at in the mechanistic model development process the agent is at, and what remains to be done for developing and fitting the model. This file provides the scaffolding context, rules, and template for the agent to write and maintain a context file, but is, itself, never modified or changed.

`odeBLP_MAIN.py`: The generalized ODE solver. Several functions are contained within `odeBLP_MAIN.py` that the agent is instructed to use when implementing the plan. Those functions include `timeseries_pull`, `observedData_pull`, `CostFunction`, `DE_Generalized`, and `DE_Results`.