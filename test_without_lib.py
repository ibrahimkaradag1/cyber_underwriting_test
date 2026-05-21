from underwriting import check_company


passed = 0
failed = 0

def check(name, condition):
    global passed, failed
    if condition:
        print("ok  -", name)
        passed += 1
    else:
        print("FAIL -", name)
        failed += 1


# missing name
r = check_company({"industry": "tech", "revenue": 1000, "coverage_limit": 500})
check("no name -> invalid", r["valid"] == False)

# negative revenue
r = check_company({"company_name": "A", "industry": "tech", "revenue": -5, "coverage_limit": 500})
check("neg revenue -> invalid", r["valid"] == False)

# zero coverage
r = check_company({"company_name": "A", "industry": "tech", "revenue": 1000, "coverage_limit": 0})
check("zero coverage -> invalid", r["valid"] == False)

# negative coverage
r = check_company({"company_name": "A", "industry": "tech", "revenue": 1000, "coverage_limit": -10})
check("negative coverage -> invalid", r["valid"] == False)

# a safe company
low = {
    "company_name": "Low",
    "industry": "tech",
    "revenue": 1000000,
    "coverage_limit": 500000,
    "mfa_enabled": True,
    "backups_tested": True,
}
r = check_company(low)
check("low valid", r["valid"] == True)
check("low risk", r["risk_category"] == "low")
check("low score 0", r["score"] == 0)

# medium risk comp
mid = {
    "company_name": "Mid",
    "industry": "tech",
    "revenue": 1000000,
    "coverage_limit": 500000,
    "mfa_enabled": False,
    "backups_tested": False,
}
r = check_company(mid)
check("mid score 55", r["score"] == 55)
check("mid risk", r["risk_category"] == "medium")

# high risk: everything bad
high = {
    "company_name": "High",
    "industry": "tech",
    "revenue": 200000000,
    "coverage_limit": 5000000,
    "mfa_enabled": False,
    "backups_tested": False,
    "prior_ransomware_incident": True,
    "sensitive_data": True,
}
r = check_company(high)
check("high risk", r["risk_category"] == "high")
check("score capped 100", r["score"] == 100)


print()
print("passed:", passed, " failed:", failed)
