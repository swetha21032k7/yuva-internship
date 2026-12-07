# Project Execution Guide

All records and results in this project are synthetic/simulated. This guide
describes how to use the existing environment and reproduce the project
phases; it does not instruct users to overwrite data unintentionally.

## Environment

From the project root in PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
python --version
python -m pip install -r requirements.txt
```

The inspected environment is Python 3.12.10. Use the existing `.venv`; do not
install dependencies unless the environment is missing a required package.
The project import test is:

```powershell
python -m pytest
```

## Existing workflow and write effects

Run the phases in this order only when you intend to reproduce them:

1. **Generate synthetic input data**

   ```powershell
   python src\generate_synthetic_data.py
   ```

   This writes and overwrites synthetic CSVs under `data/raw/`. Do not run it
   merely to read the existing reports.

2. **Clean source data**

   ```powershell
   python src\clean_data.py
   ```

   This reads `data/raw/`, writes cleaned CSVs under `data/processed/`, and
   updates its cleaning report. Do not run it if the existing cleaned files
   and reports must remain unchanged.

3. **EDA**

   ```powershell
   python src\eda_analysis.py
   ```

   Reads cleaned data and writes EDA reports, tables, and charts. The persisted
   EDA notebook showed 0 of 11 code cells marked as executed at inspection;
   the report and output files exist separately.

4. **A/B testing**

   ```powershell
   python src\ab_testing_analysis.py
   ```

5. **Difference-in-Differences**

   ```powershell
   python src\did_analysis.py
   ```

6. **CUPED**

   ```powershell
   python src\cuped_analysis.py
   ```

   The analyses read cleaned data and write their own report/output files.
   Review each script's output locations before rerunning, because outputs
   and reports may be replaced.

7. **Final documentation validation**

   ```powershell
   python src\validate_final_documentation.py
   ```

   This is a read-only documentation check apart from writing
   `reports/final_documentation_validation.txt`. It computes SHA-256 hashes
   of raw and cleaned CSV files before and after the checks to verify that
   they were not changed during validation.

## Notebooks

The notebooks are:

1. `notebooks/01_exploratory_data_analysis.ipynb`
2. `notebooks/02_ab_testing.ipynb`
3. `notebooks/03_difference_in_differences.ipynb`
4. `notebooks/04_cuped_analysis.ipynb`

To run a notebook, select the project's `.venv` kernel in Jupyter or VS Code
and execute cells from top to bottom. Notebook execution can write outputs
and may create or replace charts/reports. Do not execute generation or
cleaning cells if preserving the current CSVs is required. The EDA notebook's
saved execution metadata was 0/11 cells at final-documentation inspection;
this is disclosed rather than represented as a persisted executed notebook.

## Outputs and interpretation

- EDA: `outputs/eda/`
- A/B testing: `outputs/ab_testing/`
- DiD: `outputs/did/`
- CUPED: `outputs/cuped/`

Treatment is assigned at outlet level (11 treatment, 11 control), so the
effective assignment-unit count is 22—not the number of appointment or
customer rows. Read the corresponding report before interpreting any
confidence interval or p-value. In particular, DiD's pre-period trend
difference weakens the parallel-trends assumption, and customer-level CUPED
does not cover all appointments.

See [final_project_report.md](./final_project_report.md) for the consolidated
findings, the EDA/experiment-design pooled-versus-post-period discrepancy,
and limitations.

