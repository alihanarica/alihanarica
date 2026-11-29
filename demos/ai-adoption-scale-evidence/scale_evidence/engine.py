"""Deterministic, explainable recommendations over a bounded observation window."""

import hashlib
import json
import math
from datetime import datetime, timedelta, timezone


CONTROLS = ("legal", "privacy", "responsible_ai", "access", "support", "localization")


def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Timestamps must include a timezone")
    return dt.astimezone(timezone.utc)


def digest(value):
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def number(value, name, minimum=0):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be numeric")
    if not math.isfinite(value) or value < minimum:
        raise ValueError(f"{name} must be finite and >= {minimum}")
    return value


def ratio(numerator, denominator):
    return numerator / denominator if denominator else None


def evaluate(dataset, policy, as_of):
    """Validate input; recommend actions. Never executes a rollout or approval."""
    now = timestamp(as_of)
    if dataset.get("synthetic") is not True:
        raise ValueError("This demo accepts explicitly synthetic data only")
    if dataset.get("schema_version") != "1.0" or policy.get("schema_version") != "1.0":
        raise ValueError("Unsupported schema version")
    start, end = timestamp(dataset["window_start"]), timestamp(dataset["window_end"])
    if not start < end <= now:
        raise ValueError("Observation window must end at or before as_of")
    days = number(policy["evidence_max_age_days"], "evidence_max_age_days", 1)
    if now - end > timedelta(days=days):
        raise ValueError("Observation window is stale")
    limits = policy["thresholds"]
    for key in ("adoption", "acceptance", "review_coverage"):
        val = number(limits[key], key)
        if val > 1:
            raise ValueError(f"{key} must be <= 1")
    min_attempts = number(limits["min_attempts"], "min_attempts", 1)
    min_users = number(limits["min_active_users"], "min_active_users", 1)
    number(limits["max_negative_windows"], "max_negative_windows", 1)
    costs = policy["cost_assumptions_usd"]
    for key, val in costs.items():
        number(val, key)
    if set(costs) != {"input_per_million", "output_per_million"}:
        raise ValueError("Provide input and output token price assumptions")
    markets = dataset["markets"]
    if not markets:
        raise ValueError("At least one market is required")
    names, event_ids = set(), set()
    results = []
    for market in markets:
        code = market["market"]
        if not isinstance(code, str) or not code or code in names:
            raise ValueError("Market identifiers must be unique nonempty strings")
        names.add(code)
        eligible = market["eligible_user_ids"]
        if not eligible or len(set(eligible)) != len(eligible):
            raise ValueError(f"{code}: eligible cohort must be nonempty and unique")
        if not all(isinstance(x, str) and x for x in eligible):
            raise ValueError("Eligible IDs must be nonempty strings")
        owner = market.get("business_owner")
        if not isinstance(owner, str) or not owner.strip():
            raise ValueError(f"{code}: business_owner is required")
        hourly = number(market["loaded_hourly_cost_usd"], "loaded_hourly_cost_usd")
        support = number(market["window_support_cost_usd"], "window_support_cost_usd")
        enablement = number(market["window_enablement_cost_usd"], "window_enablement_cost_usd")
        negative = number(market["negative_value_windows"], "negative_value_windows")
        if not isinstance(negative, int):
            raise ValueError("negative_value_windows must be an integer")
        approvals = market.get("approvals", {})
        gates = []
        for control in CONTROLS:
            approval = approvals.get(control)
            reason = None
            if not isinstance(approval, dict):
                reason = "missing evidence"
            elif approval.get("status") != "approved":
                reason = "approval pending or not approved"
            elif not approval.get("owner") or not approval.get("evidence_ref"):
                reason = "missing owner or evidence reference"
            elif approval.get("product_version") != dataset["product_version"]:
                reason = "approval does not cover this product version"
            elif approval.get("market") != code:
                reason = "approval does not cover this market"
            else:
                try:
                    issued, expiry = timestamp(approval["issued_at"]), timestamp(approval["expires_at"])
                    if not issued <= now < expiry:
                        reason = "approval not yet valid or expired"
                except (KeyError, TypeError, ValueError):
                    reason = "missing or invalid approval timestamps"
            gates.append({"control": control, "pass": reason is None, "reason": reason,
                          "owner": approval.get("owner") if isinstance(approval, dict) else None,
                          "evidence_ref": approval.get("evidence_ref") if isinstance(approval, dict) else None})
        attempts, accepted, reviewed, input_tokens, output_tokens = 0, 0, 0, 0, 0
        active_users, meaningful_users = set(), set()
        net_minutes = 0.0
        for event in market["events"]:
            eid = event["event_id"]
            if not isinstance(eid, str) or not eid or eid in event_ids:
                raise ValueError("Event IDs must be globally unique nonempty strings")
            event_ids.add(eid)
            if event["user_id"] not in eligible:
                raise ValueError(f"{code}: event user outside eligible cohort")
            if event["product_version"] != dataset["product_version"]:
                raise ValueError("Mixed product versions are not comparable")
            if not start <= timestamp(event["occurred_at"]) < end:
                raise ValueError("Event outside the observation window")
            if type(event["human_reviewed"]) is not bool or type(event["accepted"]) is not bool:
                raise ValueError("Review and acceptance fields must be boolean")
            if event["accepted"] and not event["human_reviewed"]:
                raise ValueError("Accepted review preparations require human review")
            baseline = number(event["manual_baseline_minutes"], "manual_baseline_minutes")
            assisted = number(event["ai_handling_minutes"], "ai_handling_minutes")
            review = number(event["review_minutes"], "review_minutes")
            rework = number(event["rework_minutes"], "rework_minutes")
            if event["human_reviewed"] and review <= 0:
                raise ValueError("Human review must record positive review effort")
            if not event["human_reviewed"] and review != 0:
                raise ValueError("Unreviewed events cannot have review effort")
            for field in ("input_tokens", "output_tokens"):
                if type(event[field]) is not int or event[field] < 0:
                    raise ValueError("Token counts must be nonnegative integers")
            attempts += 1
            active_users.add(event["user_id"])
            input_tokens += event["input_tokens"]
            output_tokens += event["output_tokens"]
            reviewed += int(event["human_reviewed"])
            accepted += int(event["accepted"])
            # Rejected/abandoned attempts earn no baseline credit but retain all AI/review/rework effort.
            net_minutes += (baseline if event["accepted"] else 0) - assisted - review - rework
            if event["accepted"]:
                meaningful_users.add(event["user_id"])
        token_cost = (input_tokens * costs["input_per_million"] +
                      output_tokens * costs["output_per_million"]) / 1_000_000
        operating_cost = token_cost + support + enablement
        capacity_value = net_minutes / 60 * hourly
        net_value = capacity_value - operating_cost
        metrics = {
            "eligible_users": len(eligible), "active_users": len(active_users),
            "meaningful_users": len(meaningful_users), "attempts": attempts, "accepted": accepted,
            "adoption": ratio(len(meaningful_users), len(eligible)),
            "acceptance": ratio(accepted, attempts), "review_coverage": ratio(reviewed, attempts),
            "input_tokens": input_tokens, "output_tokens": output_tokens,
            "net_capacity_hours": round(net_minutes / 60, 4),
            "modeled_capacity_value_usd": round(capacity_value, 4),
            "token_cost_usd": round(token_cost, 4), "window_support_cost_usd": support,
            "window_enablement_cost_usd": enablement,
            "modeled_net_capacity_value_usd": round(net_value, 4),
            "cost_per_accepted_output_usd": round(operating_cost / accepted, 4) if accepted else None,
        }
        reasons = []
        if any(not gate["pass"] for gate in gates):
            action = "HOLD"
            reasons = [f"{g['control']}: {g['reason']}" for g in gates if not g["pass"]]
        elif attempts < min_attempts or len(active_users) < min_users:
            action = "HOLD"
            reasons = ["Insufficient observed attempts or active users"]
        elif net_value < 0 and negative >= limits["max_negative_windows"]:
            action = "RETIRE"
            reasons = ["Negative modeled value persists across the declared window history"]
        else:
            for key in ("adoption", "acceptance", "review_coverage"):
                if metrics[key] is None or metrics[key] < limits[key]:
                    reasons.append(f"{key} below threshold {limits[key]}")
            if net_value <= 0:
                reasons.append("Modeled net capacity value is not positive")
            action = "ADAPT" if reasons else "SCALE"
            if not reasons:
                reasons = ["Readiness, sample, adoption, acceptance and modeled-value criteria met"]
        results.append({"market": code, "business_owner": owner, "recommendation": action,
                        "reasons": reasons, "metrics": metrics, "readiness": gates,
                        "next_action": policy["next_actions"][action],
                        "due_date": (now + timedelta(days=7)).date().isoformat(),
                        "negative_value_windows_declared": negative})
    return {"schema_version": "1.0", "synthetic": True, "as_of": as_of,
            "workflow": dataset["workflow"], "product_version": dataset["product_version"],
            "window_start": dataset["window_start"], "window_end": dataset["window_end"],
            "dataset_sha256": digest(dataset), "policy_sha256": digest(policy),
            "policy_version": policy["policy_version"], "cost_assumptions_usd": costs,
            "limitations": ["Synthetic demonstration; no employer or patient data",
                "Recommendations require accountable human decisions",
                "Capacity value is modeled; no cash savings or causal impact established",
                "Readiness records are declarations, not verified legal clearances",
                "Window history is declared, not independently reconstructed",
                "SHA-256 detects changed inputs; it is not a signature or approval"],
            "markets": results}
