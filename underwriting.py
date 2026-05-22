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
        field_value = company.get(rule["field"])

        if field_value == rule["expected_value"]:
            score += rule["score"]
            warnings.append(rule["warning"])

    for rule in parameters["threshold_rules"]:
        if check_threshold_rule(company, rule):
            score += rule["score"]
            warnings.append(rule["warning"])

    maximum_score = parameters.get("maximum_score", 100)

    if score > maximum_score:
        score = maximum_score

    risk_category = classify_risk(score, parameters)

    return {
        "valid": True,
        "company_name": company["company_name"],
        "score": score,
        "risk_category": risk_category,
        "warnings": warnings,
    }

