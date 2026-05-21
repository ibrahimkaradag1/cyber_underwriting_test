def check_company(company):
    errors = []

    if not company.get("company_name"):
        errors.append("Company name is missing")
    if not company.get("industry"):
        errors.append("Industry is missing")
    if company.get("revenue", 0) < 0:
        errors.append("Revenue cannot be negative")
    if company.get("coverage_limit", 0) <= 0:
        errors.append("Coverage limit must be positive")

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
