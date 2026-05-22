import json
from errors import ERROR_MESSAGES
import pandas as pd

def is_missing(value):
    if value is None:
        return True
    if isinstance(value, float) and value != value:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False

def validate_parameters(parameters):
    required_keys = ["risk_factors", "threshold_rules", "risk_categories"]

    for key in required_keys:
        if key not in parameters:
            raise ValueError(f"Parameters file is missing key: {key}")
        if not isinstance(parameters[key], list):
            raise ValueError(f"Parameters key must be a list: {key}")

def load_parameters(file_path="parameters.json"):
    try:
        with open(file_path, "r", encoding="utf-8") as file:
            parameters = json.load(file)
    except FileNotFoundError:
        raise FileNotFoundError(f"Parameters file not found: {file_path}")
    except json.JSONDecodeError as error:
        raise ValueError(f"Parameters file is not valid JSON: {error}")

    validate_parameters(parameters)
    return parameters

def validate_company(company):
    errors = []

    if is_missing(company.get("company_name")):
        errors.append(ERROR_MESSAGES["missing_name"])

    if is_missing(company.get("industry")):
        errors.append(ERROR_MESSAGES["missing_industry"])

    if is_missing(company.get("revenue")):
        errors.append(ERROR_MESSAGES["missing_revenue"])
    else:
        try:
            if float(company["revenue"]) < 0:
                errors.append(ERROR_MESSAGES["negative_revenue"])
        except (ValueError, TypeError):
            errors.append(ERROR_MESSAGES["invalid_revenue"])

    if is_missing(company.get("coverage_limit")):
        errors.append(ERROR_MESSAGES["missing_coverage_limit"])
    else:
        try:
            if float(company["coverage_limit"]) <= 0:
                errors.append(ERROR_MESSAGES["non_positive_coverage_limit"])
        except (ValueError, TypeError):
            errors.append(ERROR_MESSAGES["invalid_coverage_limit"])

    return errors

def check_threshold_rule(company, rule):
    required_keys = ["field", "operator", "threshold"]
    for key in required_keys:
        if key not in rule:
            raise ValueError(f"Threshold rule is missing key: {key}")

    if rule["field"] not in company:
        raise ValueError(f"Company data is missing field required by rule: {rule['field']}")

    value = float(company[rule["field"]])
    threshold = float(rule["threshold"])
    operator = rule["operator"]
    
    if operator == ">":
        return value > threshold
    if operator == ">=":
        return value >= threshold
    if operator == "<":
        return value < threshold
    if operator == "<=":
        return value <= threshold
    if operator == "==":
        return value == threshold
    raise ValueError(f"Unsupported operator: {operator}")


def classify_risk(score, parameters):
    for category_rule in parameters["risk_categories"]:
        if category_rule["min_score"] <= score <= category_rule["max_score"]:
            return category_rule["category"]
    return "unknown"


def check_company(company, parameters=None):
    if parameters is None:
        parameters = load_parameters()

    errors = validate_company(company)

    if errors:
        return {
            "valid": False,
            "company_name": company.get("company_name"),
            "errors": errors,
        }

    score = 0
    warnings = []

    for rule in parameters["risk_factors"]:
        value = company.get(rule["field"])

        if is_missing(value):
            if rule.get("treat_missing_as_risky"):
                score += rule["score"]
                warnings.append(f"{rule['warning']} (not reported)")
            continue

        if value == rule["expected_value"]:
            score += rule["score"]
            warnings.append(rule["warning"])

    for rule in parameters["threshold_rules"]:
        try:
            if check_threshold_rule(company, rule):
                score += rule["score"]
                warnings.append(rule["warning"])
        except (ValueError, TypeError, KeyError) as error:
            warnings.append(f"Threshold rule skipped: {error}")

    maximum_score = parameters.get("maximum_score", 100)

    if score > maximum_score:
        score = maximum_score

    risk_category = classify_risk(score, parameters)

    if risk_category == "unknown":
        warnings.append("Score did not match any risk category")

    return {
        "valid": True,
        "company_name": company["company_name"],
        "score": score,
        "risk_category": risk_category,
        "warnings": warnings,
    }


def convert_to_bool(value):
    if isinstance(value, bool):
        return value

    if is_missing(value):
        return None

    text = str(value).strip().lower()

    if text == "true":
        return True

    if text == "false":
        return False

    return None


def load_companies_from_excel(file_path="companies.xlsx"):
    try:
        df = pd.read_excel(file_path)
    except FileNotFoundError:
        raise FileNotFoundError(f"Company file not found: {file_path}")

    required_columns = [
        "company_name",
        "industry",
        "revenue",
        "coverage_limit",
        "mfa_enabled",
        "backups_tested",
        "prior_ransomware_incident",
        "sensitive_data",
    ]

    missing_columns = [column for column in required_columns if column not in df.columns]

    if missing_columns:
        raise ValueError(f"Company file is missing columns: {', '.join(missing_columns)}")

    companies = []

    for _, row in df.iterrows():
        company = {
            "company_name": row["company_name"],
            "industry": row["industry"],
            "revenue": row["revenue"],
            "coverage_limit": row["coverage_limit"],
            "mfa_enabled": convert_to_bool(row["mfa_enabled"]),
            "backups_tested": convert_to_bool(row["backups_tested"]),
            "prior_ransomware_incident": convert_to_bool(row["prior_ransomware_incident"]),
            "sensitive_data": convert_to_bool(row["sensitive_data"]),
        }

        companies.append(company)

    return companies


def run_excel_batch(input_file="companies.xlsx", output_file="results.xlsx"):
    parameters = load_parameters()
    companies = load_companies_from_excel(input_file)

    results = []

    for company in companies:
        try:
            result = check_company(company, parameters)
        except Exception as error:
            results.append({
                "company_name": company.get("company_name"),
                "valid": False,
                "score": "",
                "risk_category": "",
                "warnings": "",
                "errors": f"Processing failed: {error}",
            })
            continue

        results.append({
            "company_name": result.get("company_name"),
            "valid": result["valid"],
            "score": result.get("score", ""),
            "risk_category": result.get("risk_category", ""),
            "warnings": "; ".join(result.get("warnings", [])),
            "errors": "; ".join(result.get("errors", [])),
        })

    results_df = pd.DataFrame(results)

    try:
        results_df.to_excel(output_file, index=False)
    except PermissionError:
        raise PermissionError(
            f"Could not write {output_file}. Close the file if it is open in Excel and try again."
        )

    print(f"Batch run completed. Results written to {output_file}.")


if __name__ == "__main__":
    run_excel_batch()

