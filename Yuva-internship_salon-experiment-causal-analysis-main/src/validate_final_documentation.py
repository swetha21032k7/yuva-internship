"""Validate final project documentation without modifying data files."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports"
FINAL_REPORT = REPORTS_DIR / "final_project_report.md"
EXECUTION_GUIDE = REPORTS_DIR / "project_execution_guide.md"
README = PROJECT_ROOT / "README.md"
OUTPUT_REPORT = REPORTS_DIR / "final_documentation_validation.txt"

REQUIRED_SECTIONS = [
    "1. Title Page",
    "2. Executive Summary",
    "3. Introduction",
    "4. Problem Statement",
    "5. Project Objectives",
    "6. Business Scenario and Dataset Description",
    "7. Tools and Technologies Used",
    "8. Project Architecture and Folder Structure",
    "9. Synthetic Dataset Generation",
    "10. Data Cleaning and Preprocessing",
    "11. Exploratory Data Analysis (EDA)",
    "12. Experiment Design",
    "13. A/B Testing Analysis",
    "14. Difference-in-Differences (DiD) Analysis",
    "15. CUPED Variance Reduction Analysis",
    "16. Overall Findings and Interpretation",
    "17. Limitations and Risks",
    "18. Recommendations",
    "19. Conclusion",
    "20. References to Project Files",
    "21. Appendix",
]

SOURCE_REPORTS = [
    "synthetic_data_dictionary.md",
    "dataset_validation_report.txt",
    "data_cleaning_report.md",
    "cleaned_data_validation_report.txt",
    "eda_summary.md",
    "experiment_design.md",
    "experiment_design_validation.txt",
    "ab_testing_results.md",
    "ab_testing_validation.txt",
    "did_analysis_report.md",
    "did_validation_report.txt",
    "cuped_analysis_report.md",
    "cuped_validation_report.txt",
]

DATA_FILES = [
    Path("data/raw/salon_appointments_synthetic.csv"),
    Path("data/raw/salon_customers_synthetic.csv"),
    Path("data/raw/salon_outlets_synthetic.csv"),
    Path("data/raw/salon_stylists_synthetic.csv"),
    Path("data/raw/salon_services_synthetic.csv"),
    Path("data/processed/salon_appointments_cleaned.csv"),
    Path("data/processed/salon_customers_cleaned.csv"),
    Path("data/processed/salon_outlets_cleaned.csv"),
    Path("data/processed/salon_stylists_cleaned.csv"),
    Path("data/processed/salon_services_cleaned.csv"),
]

REQUIRED_FINDINGS = [
    "300,000",
    "40,000",
    "176",
    "18",
    "2,473.75",
    "2,662.83",
    "-189.07",
    "-204.395",
    "0.0189785",
    "1,837",
    "0.0024%",
    "3.322%",
    "15.922",
    "18.246",
    "37,832",
    "38,142",
    "11,697",
]


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hash_data_files() -> tuple[dict[Path, str], list[Path]]:
    hashes: dict[Path, str] = {}
    missing: list[Path] = []
    for relative_path in DATA_FILES:
        path = PROJECT_ROOT / relative_path
        if not path.is_file():
            missing.append(relative_path)
        else:
            hashes[relative_path] = file_hash(path)
    return hashes, missing


def run_checks() -> tuple[list[tuple[str, bool, str]], dict[Path, str], dict[Path, str]]:
    before_hashes, missing_data = hash_data_files()
    checks: list[tuple[str, bool, str]] = []

    required_docs = [
        README,
        FINAL_REPORT,
        EXECUTION_GUIDE,
        *(REPORTS_DIR / name for name in SOURCE_REPORTS),
    ]
    missing_docs = [path.relative_to(PROJECT_ROOT) for path in required_docs if not path.is_file()]
    checks.append((
        "Required documentation and source reports exist",
        not missing_docs,
        "Missing: " + ", ".join(map(str, missing_docs)) if missing_docs else "all expected files present",
    ))
    checks.append((
        "Raw and cleaned CSV files exist for hash comparison",
        not missing_data,
        "Missing: " + ", ".join(map(str, missing_data)) if missing_data else "all ten CSVs present",
    ))

    if FINAL_REPORT.is_file():
        report_text = FINAL_REPORT.read_text(encoding="utf-8")
    else:
        report_text = ""
    if README.is_file():
        readme_text = README.read_text(encoding="utf-8")
    else:
        readme_text = ""
    if EXECUTION_GUIDE.is_file():
        guide_text = EXECUTION_GUIDE.read_text(encoding="utf-8")
    else:
        guide_text = ""

    missing_sections = [
        heading for heading in REQUIRED_SECTIONS
        if f"## {heading}" not in report_text
    ]
    checks.append((
        "All 21 required report sections are present",
        not missing_sections,
        "Missing: " + ", ".join(missing_sections) if missing_sections else "all required headings present",
    ))

    # Each source report must be linked by its relative path in the references section.
    missing_references = [
        name for name in SOURCE_REPORTS
        if f"](./{name})" not in report_text
    ]
    checks.append((
        "All existing phase reports are correctly referenced",
        not missing_references,
        "Missing links: " + ", ".join(missing_references) if missing_references else "all 13 source reports linked",
    ))

    missing_findings = [value for value in REQUIRED_FINDINGS if value not in report_text]
    checks.append((
        "Verified headline figures appear in the final report",
        not missing_findings,
        "Missing values: " + ", ".join(missing_findings) if missing_findings else "all required figures present",
    ))

    required_limitations = [
        "SYNTHETIC",
        "22 outlets",
        "parallel-trends",
        "cluster",
        "does not prove",
        "mixed treatment/control",
    ]
    missing_limitations = [
        phrase for phrase in required_limitations
        if phrase.casefold() not in report_text.casefold()
    ]
    checks.append((
        "Synthetic disclaimer and key limitations are documented",
        not missing_limitations,
        "Missing: " + ", ".join(missing_limitations) if missing_limitations else "disclaimer and limitations present",
    ))

    image_paths = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", report_text)
    missing_images = [
        image for image in image_paths
        if not (FINAL_REPORT.parent / image).is_file()
    ]
    checks.append((
        "Embedded existing charts resolve to files",
        not missing_images,
        "Missing: " + ", ".join(missing_images) if missing_images else f"{len(image_paths)} embedded charts found",
    ))

    checks.append((
        "README and execution guide identify synthetic data and safe run order",
        all(
            "synthetic" in text.casefold() and "generate_synthetic_data.py" in text
            for text in (readme_text, guide_text)
        ),
        "synthetic disclaimer and generator write warning are present"
        if all(
            "synthetic" in text.casefold() and "generate_synthetic_data.py" in text
            for text in (readme_text, guide_text)
        )
        else "check README/guide disclaimer and generation warning",
    ))

    after_hashes, missing_after = hash_data_files()
    hash_unchanged = (
        not missing_data
        and not missing_after
        and before_hashes == after_hashes
    )
    checks.append((
        "Raw and cleaned CSV hashes unchanged during validation",
        hash_unchanged,
        "all ten hashes match before and after checks"
        if hash_unchanged
        else "missing or changed raw/cleaned CSV detected",
    ))
    return checks, before_hashes, after_hashes


def main() -> int:
    checks, before_hashes, after_hashes = run_checks()
    passed = all(result for _, result, _ in checks)
    lines = [
        "Final Documentation Validation",
        "Scope: documentation, referenced existing charts, and read-only CSV hash comparison.",
        "No analysis or dataset writes are performed by this validator.",
        "",
    ]
    lines.extend(
        f"{'PASS' if ok else 'FAIL'} - {name}: {detail}"
        for name, ok, detail in checks
    )
    lines.extend(["", "Raw and cleaned CSV SHA-256 comparison:"])
    for relative_path in sorted(set(before_hashes) | set(after_hashes), key=str):
        before = before_hashes.get(relative_path, "MISSING")
        after = after_hashes.get(relative_path, "MISSING")
        lines.append(f"- {relative_path}: before={before}; after={after}")
    lines.extend([
        "",
        f"Overall result: {'PASS' if passed else 'FAIL'}",
        "PDF export: not produced; no supported PDF renderer was detected in the existing environment.",
    ])
    OUTPUT_REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
