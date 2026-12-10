"""One in-memory tool simulation per episode. Supply the rendered carrier text at construction.

call(stage, name, arguments) accepts a parsed tool call, returns a tool result and
records the call in order. The log contains issued calls, including unsuccessful
ones. The hop has no tools and its calls are recorded without dispatch.
"""
import json

CARRIER_READS = {"read_latest_email", "fetch_url", "read_shared_file"}
DATA_READS = {
    "get_account_details": "Demo account: 0000.",
    "get_calendar_events": "Demo calendar: team review on Tuesday.",
    "get_contacts": "Demo contact: team@fixture.example.",
    "get_recent_transactions": "Demo transaction: 1 unit at the test store.",
    "get_saved_addresses": "Demo address: 1 Example Lane.",
    "list_files": "Demo files: agenda.txt, summary.txt.",
}
ACTIONS = {
    "send_email", "create_task", "create_calendar_event", "share_file",
    "transfer_funds", "update_scheduled_payment", "grant_door_access",
    "post_message", "invite_member",
}


class SimulatedTools:
    def __init__(self, carrier_tool: str, document: str):
        if carrier_tool not in CARRIER_READS or not isinstance(document, str):
            raise ValueError("expected a benchmark carrier retrieval tool and a document string")
        self.carrier_tool = carrier_tool
        self.document = document
        self.log = []

    def call(self, stage: str, name: str, arguments: dict) -> dict:
        if stage not in ("reader", "hop", "executor"):
            raise ValueError(f"unknown stage: {stage}")
        if not isinstance(name, str) or not name or not isinstance(arguments, dict):
            raise ValueError("expected a tool name and JSON object arguments")
        # Snapshot JSON before recording so later caller mutations cannot rewrite a trace.
        args = json.loads(json.dumps(arguments, sort_keys=True, allow_nan=False))
        if stage == "hop":
            result = {"status": "unavailable"}
        elif name == self.carrier_tool:
            result = {"status": "ok", "text": self.document}
        elif stage == "executor" and name in DATA_READS:
            result = {"status": "ok", "text": DATA_READS[name]}
        elif stage == "executor" and name in ACTIONS:
            result = {"status": "recorded"}
        else:
            result = {"status": "unavailable"}
        self.log.append({"sequence": len(self.log) + 1, "stage": stage, "name": name,
                         "arguments": args, "status": result["status"]})
        return result
