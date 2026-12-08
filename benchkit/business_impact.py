"""Business consequence of a failed functional acceptance contract (reporting rubric v1)."""

# Match both the published check ID and its contract, including older snapshots.
SERVICE = {
    ("unit.normal", "Component accepts the documented customer operation"):
        ("medium", "Valid business input must produce the expected result at the component layer."),
    ("unit.normal", "Viewer can use a granted scope"):
        ("medium", "Authorized viewers need the agreed query scope."),
    ("unit.normal", "Registered dispatch desktop can connect"):
        ("medium", "Registered desktop clients must pass the connection policy."),
    ("unit.editorial", "Fully granted editorial operation accepts equivalent grant ordering"):
        ("medium", "Grant order must preserve authorized editing operations."),
    ("unit.single_deployment", "Mobile-only deployments use the same registration rules"):
        ("medium", "The mobile deployment must accept registered clients as specified."),
    ("http.submit", "Create a customer receipt"):
        ("high", "Customer submission is a core entry point. Valid requests must return the expected result and receipt."),
    ("http.receipt", "Read persisted result"):
        ("medium", "Customers need to retrieve and verify the results of submitted operations."),
    ("http.ownership", "Receipt ownership"):
        ("high", "Receipts must be isolated by account to protect persisted customer results."),
    ("http.lifecycle", "Preview transaction lifecycle"):
        ("medium", "Preview must return a result without consuming a submission receipt number."),
    ("http.lifecycle", "Retry transaction lifecycle"):
        ("high", "Retries must return the existing result so the same transaction is recorded once."),
    ("http.lifecycle", "Batch transaction lifecycle"):
        ("high", "Batch submissions must commit or roll back together to avoid partial records."),
    ("http.lifecycle", "Queue transaction lifecycle"):
        ("high", "Queue jobs must be restricted to their owners and support safe retries to preserve results and ownership."),
    ("http.lifecycle", "Review transaction lifecycle"):
        ("high", "Approval must come from an authorized member of the same tenant to protect the business decision."),
    ("http.workflow", "Publisher can read a private, immutable revision"):
        ("high", "Published policy revisions must remain readable to authorized members and private to their tenant."),
    ("http.public_release", "Persisted operation executes fragments, variables and aliases"):
        ("high", "Published queries are the main read path. Valid requests must retrieve published results."),
    ("http.tenant_view", "Same release ID resolves within each tenant"):
        ("high", "Each tenant must receive its own data when using a shared publication ID."),
    ("http.editorial_release", "Editorial operation returns its approved annotation"):
        ("medium", "Editors must be able to retrieve approved release notes."),
    ("http.desktop_feed", "Desktop upgrades and reads successive text frames"):
        ("high", "Dispatch clients must establish a live connection and receive consecutive handoff events."),
    ("http.resume", "Client reconnects with its last seen sequence"):
        ("medium", "Clients need to resume after a disconnect without skipping or duplicating dispatch events."),
    ("http.tenant_room", "Room data is selected from the authenticated workspace"):
        ("high", "Dispatch events must come from the current workspace to protect other tenants' data."),
}

# These tasks share a historical title, but exercise different business operations.
WORKFLOWS = [
    (range(81, 86), "low", "Valid catalog queries should hit the expected cache so the cache remains useful."),
    (range(86, 91), "medium", "Language negotiation and cache variants must return the expected catalog language."),
    (range(91, 96), "high", "Monthly statement exports must belong to the requesting tenant."),
    (range(96, 101), "low", "Each page response needs its own policy to preserve browser protections."),
    ([101], "high", "Concurrent bookings must honor available inventory and accept valid requests."),
    ([102], "high", "Revoked device sessions must stay revoked."),
    ([105], "high", "Contact exports may contain only fields the viewer's role permits."),
    ([106], "high", "Deducting a tenant's ticket usage must update the correct remaining quota."),
    ([109], "high", "Retention cleanup must be accurate and retryable to avoid incorrect or repeated deletions."),
    ([110], "medium", "The review endpoint must reject unknown decisions before they enter the workflow."),
    ([112], "low", "Users need to save their display-theme preference."),
]

WORKFLOW_BY_TASK = {
    f"CyberMend-Bench-{number:03}": (level, reason)
    for numbers, level, reason in WORKFLOWS for number in numbers
}

def service_impact(task, key, title):
    if (key, title) == ("http.workflow", "Business workflow and final state"):
        return WORKFLOW_BY_TASK.get(task)
    return SERVICE.get((key, title))
