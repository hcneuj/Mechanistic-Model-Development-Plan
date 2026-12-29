# Developing Mechanistic Models Using Agentic AI

Our structured plan is a formalized protocol to guide agentic AI in developing systems of ordinary differential equations for any dataset. The use of this plan relies on the agent, as well as the user's knowledge and expertise.

NOTE: These instructions and testbed implementations are all run using Windows OS.

## Repository Structure

```text
Mechanistic-Model-Development-Plan/
├── README.md
│
├── Mechanistic Model Development Plan Files/
│   ├── README.md
│   ├── Mechanistic_Model_Development_Plan.md
│   ├── odeBLP_MAIN.py
│   └── RUN_PLAN_TEMPLATE.md
│
└── Testbed Models/
    ├── README.md
    │
    ├── Glycolysis/
    │   ├── README.md
    │   └── Run Files/
    │       ├── isolated-claude-settings.json
    │       ├── Mechanistic_Model_Development_Plan.md
    │       ├── odeBLP_MAIN.py
    │       ├── RUN_PLAN_TEMPLATE.md
    │       ├── S1data.csv
    │       ├── S2data.csv
    │       ├── S3data.csv
    │       ├── S4data.csv
    │       ├── S5data.csv
    │       ├── S6data.csv
    │       └── S7data.csv
    │
    └── PredPrey/
        ├── README.md
        └── Run Files/
            ├── isolated-claude-settings.json
            ├── Mechanistic_Model_Development_Plan.md
            ├── odeBLP_MAIN.py
            ├── RUN_PLAN_TEMPLATE.md
            └── PredPrey_data.csv
```
## Usage

Beyond user data file(s), the three files required to implement
the plan are `Mechanistic_Model_Development_Plan.md`,
`RUN_PLAN_TEMPLATE.md`, and `odeBLP_MAIN.py`.
Algorithm 1 presents the general implementation.

<table>
  <tr>
    <th align="left">Algorithm 1</th>
  </tr>
  <tr>
    <td>
      <p>
        <strong>Step 1:</strong> Fill in §1A of
        <code>@Mechanistic_Model_Development_Plan.md</code>
      </p>
      <blockquote>
        <table>
          <tr>
            <th colspan="3" align="left">User-Specified Fields</th>
          </tr>
          <tr>
            <th align="left">Field</th>
            <th align="center">Required?</th>
            <th align="left">Your Value</th>
          </tr>
          <tr>
            <td><strong>Domain / mechanism being modeled</strong></td>
            <td align="center"><strong>Required</strong></td>
            <td><em>[e.g., influenza infection within a mouse host]</em></td>
          </tr>
          <tr>
            <td><strong>Known / assumed mechanisms or domain knowledge</strong></td>
            <td align="center">Optional</td>
            <td><em>[prior structure, conservation laws, or constraints to honor — leave blank if none]</em></td>
          </tr>
          <tr>
            <td><strong>Units for the time / state variables</strong></td>
            <td align="center">Optional</td>
            <td><em>[specify only to override Claude Code's inference]</em></td>
          </tr>
          <tr>
            <td><strong>Note on data layout</strong></td>
            <td align="center">Optional</td>
            <td><em>[e.g., "variable B is in a separate file" — otherwise Claude Code discovers the files itself]</em></td>
          </tr>
          <tr>
            <td><strong>Unobserved (latent) variables to include</strong></td>
            <td align="center">Optional</td>
            <td><em>[name any unobserved state the model should include; write "none" to forbid latent states; leave blank for Claude Code to raise the question if data and evidence suggest it]</em></td>
          </tr>
          <tr>
            <td><strong>Parameter search scale</strong></td>
            <td align="center">Optional</td>
            <td><em>[scale for the parameter search bounds/transforms — leave blank for default, Claude Code's per-parameter judgment, with each choice justified and logged; name individual parameters, specify "all log10", or specify "all linear" to change only when overriding default]</em></td>
          </tr>
          <tr>
            <td><strong>Error scale (RMSLE)</strong></td>
            <td align="center">Optional</td>
            <td><em>[per-state error — leave blank for default, log10 for every state; name the states to change only when overriding default]</em></td>
          </tr>
          <tr>
            <td><strong>CPU cores to use for fitting</strong></td>
            <td align="center">Optional</td>
            <td><em>[how many cores DE fit may use — leave blank for default, half the cores available on machine]</em></td>
          </tr>
        </table>
      </blockquote>
      <p>
        <strong>Step 2:</strong> Send initial prompt.
      </p>
      <blockquote>
        <table>
          <tr>
            <th align="left">Initial Prompt</th>
          </tr>
          <tr>
            <td>
              <code>Implement @Mechanistic_Model_Development_Plan.md on @&lt;data_file&gt;. Known: &lt;Domain relevant context&gt;. Kinetics MUST be reproduced.</code>
            </td>
          </tr>
        </table>
      </blockquote>
    </td>
  </tr>
</table>

## Case Studies
Two case study implementations of this plan are included in this repository. The two testbed models are:

- [3-species cyclic Lotka–Volterra model](./Testbed%20Models/PredPrey/)
- [7-metabolite glycolysis model](./Testbed%20Models/Glycolysis/)