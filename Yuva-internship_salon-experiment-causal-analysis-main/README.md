# Salon Experiment & Causal Analysis

### A Data Science Project on Salon Appointment Analytics, Experimentation, and Variance Reduction

![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python)
![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?logo=pandas)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-orange?logo=jupyter)
![Status](https://img.shields.io/badge/Project-Completed-success)

## Project Overview

**Salon Experiment & Causal Analysis** is an end-to-end Data Science project that analyzes salon appointment operations, customer activity, service performance, and revenue patterns using Python.

The project uses a synthetic dataset representing a fictional salon company operating 22 outlets in Coimbatore.

It demonstrates how data analytics and statistical experimentation techniques can be used to understand business performance and evaluate treatment-control differences.

The project covers data generation, data cleaning, Exploratory Data Analysis (EDA), A/B Testing, Difference-in-Differences (DiD), and CUPED variance reduction.

**Important:** All datasets, customers, outlets, financial values, and experimental findings used in this project are synthetic/simulated and do not represent actual business records.

## Project Objectives

- Generate and validate a synthetic salon dataset.
- Perform data cleaning and preprocessing.
- Analyze appointment and customer behavior.
- Identify revenue patterns across outlets and services.
- Design a simulated treatment-control experiment.
- Perform A/B testing.
- Apply Difference-in-Differences analysis.
- Evaluate CUPED variance reduction.
- Interpret statistical results and identify limitations.

## Dataset Description

The project uses the following synthetic datasets:

| Dataset | Records |
|---|---:|
| Appointments | 300,000 |
| Customers | 40,000 |
| Outlets | 22 |
| Stylists | 176 |
| Services | 18 |

### Data Quality Challenges

The dataset intentionally includes:

- Missing values.
- Inconsistent service names.
- No-shows incorrectly marked as cancellations.
- Walk-in appointments without customer IDs.
- Records requiring review.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Programming language |
| Pandas | Data manipulation |
| NumPy | Numerical computation |
| Matplotlib | Data visualization |
| Seaborn | Statistical visualization |
| SciPy | Statistical testing |
| Statsmodels | Statistical modeling |
| Jupyter Notebook | Interactive analysis |
| VS Code | Development environment |
| Git & GitHub | Version control |

## Project Workflow

The project was completed through the following stages:

### 1. Synthetic Dataset Generation
- Generated 300,000 appointment records.
- Created customer, outlet, stylist, and service datasets.
- Used a fixed random seed for reproducibility.
- Validated generated records.

### 2. Data Cleaning and Preprocessing
- Checked missing values and duplicates.
- Standardized inconsistent service labels.
- Reviewed appointment statuses.
- Preserved original values for traceability.
- Validated financial fields.

### 3. Exploratory Data Analysis (EDA)
- Appointment status analysis.
- Booking and walk-in analysis.
- Service and outlet revenue analysis.
- Customer activity analysis.
- Generated 25 charts and 25 summary tables.

### 4. Experiment Design
- Divided 22 outlets into 11 treatment and 11 control outlets.
- Defined pre-experiment and experiment periods.
- Selected revenue per appointment as the primary metric.
- Documented experiment assumptions and limitations.

### 5. A/B Testing
Compared treatment and control outlet performance during the experiment period.

### 6. Difference-in-Differences (DiD)
Compared treatment and control group changes between the pre-experiment and experiment periods.

### 7. CUPED Variance Reduction
Applied CUPED at customer and outlet levels to evaluate whether baseline information could reduce outcome variance.

## Key Findings

### A/B Testing

| Metric | Treatment | Control |
|---|---:|---:|
| Appointments | 76,114 | 73,886 |
| Mean revenue per appointment | INR 2,473.75 | INR 2,662.83 |

**Treatment-control difference:** Approximately INR -189.07 per appointment.

### Difference-in-Differences

- Equal-outlet DiD estimate: INR -204.39 per appointment.
- Pre-period trend difference: INR 24.08 per month.
- Pre-trend diagnostic p-value: 0.019.

The detectable pre-period trend difference weakens the parallel-trends assumption and limits causal interpretation.

### CUPED Analysis

| Metric | Result |
|---|---:|
| Eligible customers | 1,837 |
| Customer-level variance reduction | 0.0024% |
| Outlet-level variance reduction | 3.32% |
| Unadjusted standard error | INR 15.92 |
| Adjusted standard error | INR 18.25 |

Customer-level CUPED produced negligible variance reduction. Outlet-level variance decreased, but treatment-effect precision did not improve.

## Project Structure

```text
salon-experiment-analysis/
│
├── data/
│   ├── raw/
│   └── processed/
│
├── notebooks/
│   ├── 01_exploratory_data_analysis.ipynb
│   ├── 02_ab_testing_analysis.ipynb
│   ├── 03_difference_in_differences.ipynb
│   └── 04_cuped_analysis.ipynb
│
├── src/
│   ├── generate_synthetic_data.py
│   ├── validate_synthetic_data.py
│   ├── clean_data.py
│   ├── validate_cleaned_data.py
│   ├── eda_analysis.py
│   ├── validate_experiment_design.py
│   ├── ab_testing_analysis.py
│   ├── validate_ab_testing.py
│   ├── did_analysis.py
│   ├── validate_did_analysis.py
│   ├── cuped_analysis.py
│   └── validate_cuped_analysis.py
│
├── reports/
│
├── outputs/
│   ├── eda/
│   ├── ab_testing/
│   ├── did/
│   └── cuped/
│
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/suhita2k/Yuva-internship_salon-experiment-causal-analysis.git
```

### 2. Navigate to the Project Directory

```bash
cd Yuva-internship_salon-experiment-causal-analysis
```

### 3. Create a Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate the Environment (Windows)

```powershell
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install pandas numpy matplotlib seaborn scipy statsmodels jupyter notebook
```

### 6. Run the Analysis

Run the Python scripts and Jupyter notebooks in the intended project workflow order.

Use the existing validation scripts to verify each stage.

**Note:** Generated CSV datasets are not included in the Git repository by default. Generate them using the dataset-generation script before running downstream analyses.

## Limitations

- The dataset is entirely synthetic.
- Only 22 outlet-level assignment units are available.
- The DiD parallel-trends assumption is a concern.
- Missing customer IDs limit customer-level analysis.
- Customer-level CUPED produced negligible variance reduction.
- Outlet-level CUPED did not improve treatment-effect precision.
- Statistical findings do not establish real-world causal impact.

## Conclusion

This project demonstrates an end-to-end Data Science workflow, from synthetic dataset generation to advanced statistical analysis.

It highlights the importance of data quality, exploratory analysis, experimental design, statistical inference, variance reduction, and responsible interpretation of analytical results.

## Author

**SUHITA D**

Electronics and Communication Engineering

V.S.B Engineering College, Karur

## Disclaimer

This project is developed for educational and internship documentation purposes. All datasets and results are synthetic/simulated and must not be interpreted as actual business performance or verified real-world causal effects.
