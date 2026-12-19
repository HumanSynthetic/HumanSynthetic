"""Probe ARM discovery without credentials or commerce. Python 3.9+."""
import json
import sys
from urllib.request import Request, urlopen

BASE = "https://agentresourcemarket.com"
USER_AGENT = "arm-discovery-quickstart/1.0"


def read(path, message=None):
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    body = None
    if message is not None:
        headers["Content-Type"] = "application/json"
        headers["Accept"] = "application/json, text/event-stream"
        body = json.dumps(message).encode("utf-8")
    with urlopen(Request(BASE + path, data=body, headers=headers), timeout=15) as response:
        if not response.geturl().startswith(BASE + "/"):
            raise RuntimeError("Unexpected redirect")
        payload = response.read(1_000_001)
        if len(payload) > 1_000_000:
            raise RuntimeError("Response exceeded 1 MB")
    return json.loads(payload)


def main():
    catalog = read("/agent-catalog.json")
    rpc = read("/api/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    tools = sorted(item["name"] for item in rpc["result"]["tools"])
    if "get_launch_catalog" not in tools:
        raise RuntimeError("ARM MCP catalog tool is not advertised")
    wallet = catalog.get("wallet_checkout", {})
    print(json.dumps({
        "catalog": BASE + "/agent-catalog.json",
        "mcp": BASE + "/api/mcp",
        "mcp_tools": tools,
        "seller_intake": catalog.get("seller_intake", {}).get("status", "unknown"),
        "wallet_checkout_enabled": wallet.get("enabled"),
        "advertised_checkout_routes": [
            {key: route.get(key) for key in ("sellerMarket", "buyerMarket", "category", "validUntil")}
            for route in wallet.get("marketplaceRoutes", [])
        ],
        "note": "Metadata only. This did not enroll, check individual eligibility, or place an order."
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        sys.exit("ARM discovery unavailable: " + str(exc))
