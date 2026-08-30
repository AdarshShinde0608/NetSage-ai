"""
Comparison Engine — NetSage AI  (backend/engine/comparison.py)
Compares AI Diagnosis against deterministic Python findings (Section 9).
Replaces backend/services/comparison_service.py.
"""
from typing import Any, Dict, List


def compare_findings(
    ai_diagnosis: Dict[str, Any],
    python_findings: List[Dict[str, Any]],
    show_output: str = "",
) -> Dict[str, Any]:
    """
    Compares AI and Python findings.
    Returns AGREEMENT, PARTIAL AGREEMENT, CONFLICT, or INSUFFICIENT EVIDENCE.
    """
    if not show_output or len(show_output.strip()) < 15:
        return {
            "status": "INSUFFICIENT EVIDENCE",
            "ai_root_cause": ai_diagnosis.get("root_cause", "Unknown"),
            "python_primary_rule": "NONE",
            "confidence_match": 0.0,
            "details": "Insufficient CLI show command evidence for definitive comparison.",
        }

    ai_rc = (ai_diagnosis.get("root_cause") or "").lower()
    ai_confidence = float(ai_diagnosis.get("confidence", 0.7))

    failed_rules = [f for f in python_findings if f.get("status") == "FAIL"]

    if not failed_rules:
        if ai_confidence > 0.8 and "no issue" not in ai_rc and "insufficient" not in ai_rc:
            return {
                "status": "PARTIAL AGREEMENT",
                "ai_root_cause": ai_diagnosis.get("root_cause"),
                "python_primary_rule": "ALL_RULES_PASS",
                "confidence_match": 0.65,
                "details": (
                    f"Deterministic Python checks passed, but AI identified potential "
                    f"higher-level issue: {ai_diagnosis.get('root_cause')}."
                ),
            }
        return {
            "status": "AGREEMENT",
            "ai_root_cause": ai_diagnosis.get("root_cause"),
            "python_primary_rule": "ALL_RULES_PASS",
            "confidence_match": 1.0,
            "details": "Both Python deterministic checks and AI report normal operations or concordant state.",
        }

    primary_rule = failed_rules[0]
    rule_id = (primary_rule.get("rule_id") or primary_rule.get("rule", "")).lower()
    py_finding = (primary_rule.get("finding") or "").lower()

    domain_keywords = {
        "route": ["route", "routing", "next hop", "gateway of last resort", "static"],
        "vlan": ["vlan", "trunk", "switchport", "access mode", "native"],
        "ip": ["duplicate", "subnet", "mask", "address", "conflict"],
        "gateway": ["gateway", "default-router", "unreachable gateway"],
        "interface": ["interface", "shutdown", "down", "protocol", "administratively down"],
        "dhcp": ["dhcp", "pool", "excluded-address", "lease"],
        "acl": ["acl", "access-list", "deny", "permit", "firewall"],
        "nat": ["nat", "pat", "overload", "translation", "inside source"],
        "dns": ["dns", "domain-lookup", "name-server", "resolution"],
    }

    matched_domain = None
    for domain, kws in domain_keywords.items():
        py_has = any(k in rule_id or k in py_finding for k in kws)
        ai_has = any(k in ai_rc for k in kws)
        if py_has and ai_has:
            matched_domain = domain
            break

    if matched_domain:
        return {
            "status": "AGREEMENT",
            "ai_root_cause": ai_diagnosis.get("root_cause"),
            "python_primary_rule": primary_rule.get("rule_id") or primary_rule.get("rule"),
            "confidence_match": 0.95,
            "details": (
                f"Concordant finding in {matched_domain.upper()} domain: "
                "Both AI and Python agree on root cause."
            ),
        }

    if ai_confidence < 0.65 or "possible" in ai_rc or "potential" in ai_rc or "insufficient" in ai_rc:
        return {
            "status": "PARTIAL AGREEMENT",
            "ai_root_cause": ai_diagnosis.get("root_cause"),
            "python_primary_rule": primary_rule.get("rule_id") or primary_rule.get("rule"),
            "confidence_match": 0.60,
            "details": (
                f"AI expresses uncertainty ({ai_confidence:.0%}) while Python rule "
                f"{primary_rule.get('rule_id')} flagged a deterministic failure."
            ),
        }

    return {
        "status": "CONFLICT",
        "ai_root_cause": ai_diagnosis.get("root_cause"),
        "python_primary_rule": primary_rule.get("rule_id") or primary_rule.get("rule"),
        "confidence_match": 0.30,
        "details": (
            f"Finding Conflict: AI suggests '{ai_diagnosis.get('root_cause')}', "
            f"but Python rule checker detected '{primary_rule.get('finding')}'. "
            "Flagged for mandatory human review."
        ),
    }
