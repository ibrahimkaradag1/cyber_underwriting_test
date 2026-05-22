import json
from errors import ERROR_MESSAGES
import pandas as pd


def load_parameters(file_path="parameters.json"):
    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)
    
def validate_company(company):
    errors = []

    if not company.get("company_name"):
        errors.append(ERROR_MESSAGES["missing_name"])

    if not company.get("industry"):
        errors.append(ERROR_MESSAGES["missing_industry"])

    if "revenue" not in company:
        errors.append(ERROR_MESSAGES["missing_revenue"])
    else:
        try:
            if float(company["revenue"]) < 0:
                errors.append(ERROR_MESSAGES["negative_revenue"])
        except ValueError:
            errors.append("Revenue must be a number")

    if "coverage_limit" not in company:
        errors.append(ERROR_MESSAGES["missing_coverage_limit"])
    else:
        try:
            if float(company["coverage_limit"]) <= 0:
                errors.append(ERROR_MESSAGES["non_positive_coverage_limit"])
        except ValueError:
            errors.append("Coverage limit must be a number")

    return errors

def check_threshold_rule(company, rule):
    required_keys = ["field", "operator", "threshold"]

    for key in required_keys:
        if key not in rule:
            raise ValueError(f"Threshold rule is missing required key: {key}")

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

def check_company(company):
    errors = []

    if not company.get("company_name"):
        errors.append(ERROR_MESSAGES["missing_name"])
    if not company.get("industry"):
        errors.append(ERROR_MESSAGES["missing_industry"])
    if company.get("revenue", 0) < 0:
        errors.append(ERROR_MESSAGES["negative_revenue"])
    if company.get("coverage_limit", 0) <= 0:
        errors.append(ERROR_MESSAGES["non_positive_coverage_limit"])

    if errors:
        return {"valid": False, "errors": errors}

    score = 0
    warnings = []

    if not company.get("mfa_enabled"):
        score += 30
        warnings.append("Missing multi-factor authentication")

    if not company.get("backups_tested"):
        score += 25
        warnings.append("Backups are not tested")

    if company.get("prior_ransomware_incident"):
        score += 30
        warnings.append("Prior ransomware incident")

    if company.get("revenue", 0) > 100_000_000:
        score += 15
        warnings.append("Large company exposure")

    if company.get("sensitive_data"):
        score += 15
        warnings.append("Sensitive data exposure")

    if score > 100:
        score = 100

    if score >= 70:
        risk = "high"
    elif score >= 40:
        risk = "medium"
    else:
        risk = "low"

    return {
        "valid": True,
        "company_name": company["company_name"],
        "score": score,
        "risk_category": risk,
        "warnings": warnings,
    }
