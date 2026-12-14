"""Pure functions: verify a probe's measurement path before trusting it.

Shell only: the shapes and decision rules, no probing implementation.
Evidence is passed in as data; nothing here touches the network.
"""


def verify_path(evidence):
    """Classify the measurement path from evidence dict.

    Keys (all optional): bypass_flag (bool), via_expected_channel (bool),
    observed_marker (str), expected_marker (str).
    Returns {"status": verified|bypassed|unverified, "reasons": [...]}.
    Absence of positive evidence is unverified, never verified.
    """
    evidence = evidence or {}
    reasons = []
    if evidence.get("bypass_flag"):
        reasons.append("bypass flag was set on the probe")
        return {"status": "bypassed", "reasons": reasons}
    if evidence.get("via_expected_channel") is False:
        reasons.append("probe did not go via the expected channel")
        return {"status": "bypassed", "reasons": reasons}
    observed = evidence.get("observed_marker")
    expected = evidence.get("expected_marker")
    if observed is not None and expected is not None and observed != expected:
        reasons.append("observed marker does not match expected marker")
        return {"status": "bypassed", "reasons": reasons}
    if evidence.get("via_expected_channel") is True:
        reasons.append("probe confirmed via expected channel")
        if observed is not None and observed == expected:
            reasons.append("marker matches")
        return {"status": "verified", "reasons": reasons}
    reasons.append("no positive path evidence")
    return {"status": "unverified", "reasons": reasons}


def trust_verdict(result):
    """Decide whether a probe result may support conclusions.

    result: {"value": ..., "path_evidence": {...}}
    Only a verified path is trusted.
    """
    path = verify_path((result or {}).get("path_evidence"))
    trusted = path["status"] == "verified"
    return {
        "trust": "trusted" if trusted else "untrusted",
        "may_conclude": trusted,
        "path_status": path["status"],
        "reasons": path["reasons"],
    }


def classify_observation(previous_trusted_value, new_result):
    """Fold a new result into the last trusted value without flapping.

    Untrusted data never replaces a trusted value; with no previous
    trusted value the observation is inconclusive.
    """
    verdict = trust_verdict(new_result)
    if verdict["trust"] == "trusted":
        return {"action": "accept", "value": new_result.get("value"),
                "trust": "trusted"}
    if previous_trusted_value is not None:
        return {"action": "hold_previous", "value": previous_trusted_value,
                "trust": "untrusted"}
    return {"action": "inconclusive", "value": None, "trust": "untrusted"}


def summarize(results):
    """Count trusted/untrusted results in a batch."""
    verdicts = [trust_verdict(r) for r in results]
    trusted = sum(1 for v in verdicts if v["trust"] == "trusted")
    return {
        "trusted": trusted,
        "untrusted": len(verdicts) - trusted,
        "may_conclude_any": trusted > 0,
    }
