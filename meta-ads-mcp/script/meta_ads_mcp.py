from __future__ import annotations

import csv
import os
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Literal

import requests
from dotenv import load_dotenv
from facebook_business.adobjects.adaccount import AdAccount
from facebook_business.adobjects.campaign import Campaign
from facebook_business.api import FacebookAdsApi
from mcp.server.fastmcp import FastMCP


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_FIELDS = [
    "campaign_name",
    "adset_name",
    "ad_name",
    "impressions",
    "reach",
    "clicks",
    "spend",
    "ctr",
    "cpc",
    "cpm",
    "actions",
    "action_values",
]

mcp = FastMCP(
    "meta-ads",
    instructions=(
        "Tools for Meta/Facebook Ads reporting. Reads credentials from the "
        ".env file next to meta_ads_mcp.py."
    ),
)


def _load_config() -> None:
    load_dotenv(BASE_DIR / ".env")


def _get_env(name: str) -> str:
    value = os.getenv(name, "")
    if not value or value.startswith("your-") or value == "act_1234567890":
        raise ValueError(f"Missing {name}. Fill it in at {BASE_DIR / '.env'}.")
    return value


def _normalize_account_id(account_id: str) -> str:
    return account_id if account_id.startswith("act_") else f"act_{account_id}"


def _ad_account() -> AdAccount:
    _load_config()
    app_id = os.getenv("META_APP_ID") or None
    app_secret = os.getenv("META_APP_SECRET") or None
    FacebookAdsApi.init(
        app_id=None if app_id and app_id.startswith("your-") else app_id,
        app_secret=None if app_secret and app_secret.startswith("your-") else app_secret,
        access_token=_get_env("META_ACCESS_TOKEN"),
    )
    return AdAccount(_normalize_account_id(_get_env("META_AD_ACCOUNT_ID")))


def _meta_token() -> str:
    _load_config()
    return _get_env("META_ACCESS_TOKEN")


def _ad_account_id() -> str:
    _load_config()
    return _normalize_account_id(_get_env("META_AD_ACCOUNT_ID"))


def _fields(fields: str | None, default: list[str]) -> list[str]:
    if not fields:
        return default
    return [field.strip() for field in fields.split(",") if field.strip()]


def _date_range(since: str | None, until: str | None) -> tuple[str, str]:
    if since and until:
        return since, until
    yesterday = date.today() - timedelta(days=1)
    fallback = yesterday.isoformat()
    return since or fallback, until or fallback


def _split_csv(value: str | None) -> list[str] | None:
    if not value:
        return None
    return [item.strip() for item in value.split(",") if item.strip()]


def _flatten_actions(row: dict[str, Any]) -> dict[str, Any]:
    for key in ("actions", "action_values"):
        values = row.pop(key, None)
        if not isinstance(values, list):
            continue
        for item in values:
            action_type = item.get("action_type")
            if action_type:
                row[f"{key}.{action_type}"] = item.get("value")
    return row


def _write_csv(rows: list[dict[str, Any]], output_path: str) -> str:
    path = (BASE_DIR / output_path).resolve()
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = sorted({key for row in rows for key in row.keys()})
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return str(path)


def _graph_get(path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    payload = {"access_token": _meta_token(), **(params or {})}
    response = requests.get(f"https://graph.facebook.com/v25.0/{path}", params=payload, timeout=30)
    data = response.json()
    if "error" in data:
        raise ValueError(data["error"])
    return data


def _graph_post(path: str, params: dict[str, Any]) -> dict[str, Any]:
    payload = {"access_token": _meta_token(), **params}
    response = requests.post(f"https://graph.facebook.com/v25.0/{path}", data=payload, timeout=30)
    data = response.json()
    if "error" in data:
        raise ValueError(data["error"])
    return data


def _all_campaigns(fields: str = "id,name,status,effective_status,objective") -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    url_path = f"{_ad_account_id()}/campaigns"
    params: dict[str, Any] | None = {"fields": fields, "limit": 100}
    next_url: str | None = None

    while True:
        if next_url:
            response = requests.get(next_url, timeout=30)
            data = response.json()
            if "error" in data:
                raise ValueError(data["error"])
        else:
            data = _graph_get(url_path, params)

        rows.extend(data.get("data", []))
        next_url = data.get("paging", {}).get("next")
        if not next_url:
            return rows
        params = None


def _campaign_report_text() -> str:
    rows = _all_campaigns()
    active = [row for row in rows if row.get("status") == "ACTIVE" or row.get("effective_status") == "ACTIVE"]
    paused = [row for row in rows if row.get("status") == "PAUSED" or row.get("effective_status") == "PAUSED"]

    lines = [
        "Bao cao Facebook Ads - Campaign",
        f"Tai khoan: {_ad_account_id()}",
        f"Tong campaign: {len(rows)}",
        f"Dang bat ACTIVE: {len(active)}",
        f"Dang tat PAUSED: {len(paused)}",
        "",
        "Dang bat:",
    ]
    lines.extend([f"- {row['name']} ({row['id']})" for row in active] or ["- Khong co"])
    lines.extend(["", "Dang tat:"])
    lines.extend([f"- {row['name']} ({row['id']})" for row in paused] or ["- Khong co"])
    return "\n".join(lines)


def _telegram_send_message(text: str, chat_id: str | None = None) -> dict[str, Any]:
    _load_config()
    token = _get_env("TELEGRAM_BOT_TOKEN")
    target_chat_id = chat_id or _get_env("TELEGRAM_CHAT_ID")
    response = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data={"chat_id": target_chat_id, "text": text},
        timeout=30,
    )
    data = response.json()
    if not data.get("ok"):
        raise ValueError(data)
    return data


@mcp.tool()
def check_meta_ads_config() -> dict[str, Any]:
    """Check whether required Meta Ads environment values are present."""
    _load_config()
    keys = ["META_ACCESS_TOKEN", "META_AD_ACCOUNT_ID"]
    status = {}
    for key in keys:
        value = os.getenv(key, "")
        status[key] = bool(value and not value.startswith("your-") and value != "act_1234567890")
    return {"env_file": str(BASE_DIR / ".env"), "ready": all(status.values()), "keys": status}


@mcp.tool()
def list_campaigns(fields: str | None = None, limit: int = 100) -> list[dict[str, Any]]:
    """List campaigns for the configured ad account."""
    account = _ad_account()
    selected_fields = _fields(fields, ["id", "name", "status", "objective"])
    params = {"limit": limit}
    return [dict(campaign) for campaign in account.get_campaigns(fields=selected_fields, params=params)]


@mcp.tool()
def create_campaign(
    name: str,
    objective: str = "OUTCOME_TRAFFIC",
    status: Literal["PAUSED", "ACTIVE"] = "PAUSED",
) -> dict[str, Any]:
    """Create a Meta Ads campaign. Defaults to PAUSED so it will not spend immediately."""
    account = _ad_account()
    campaign = account.create_campaign(
        fields=["id", "name", "status", "effective_status", "objective"],
        params={
            "name": name,
            "objective": objective,
            "status": status,
            "buying_type": "AUCTION",
            "special_ad_categories": [],
            "is_adset_budget_sharing_enabled": False,
        },
    )
    return dict(campaign)


@mcp.tool()
def set_campaign_status(campaign_id: str, status: Literal["ACTIVE", "PAUSED"]) -> dict[str, Any]:
    """Set one campaign to ACTIVE or PAUSED."""
    _ad_account()
    result = Campaign(campaign_id).api_update(params={"status": status})
    return {"campaign_id": campaign_id, "status": status, "result": dict(result)}


@mcp.tool()
def pause_all_campaigns() -> dict[str, Any]:
    """Pause every campaign currently ACTIVE in the configured ad account."""
    rows = _all_campaigns()
    active = [row for row in rows if row.get("status") == "ACTIVE" or row.get("effective_status") == "ACTIVE"]
    results = []
    for row in active:
        results.append(
            {
                "id": row["id"],
                "name": row.get("name"),
                "result": _graph_post(row["id"], {"status": "PAUSED"}),
            }
        )
    return {"active_before": len(active), "paused": results}


@mcp.tool()
def delete_campaign(campaign_id: str) -> dict[str, Any]:
    """Delete a campaign by ID."""
    _ad_account()
    result = Campaign(campaign_id).api_delete()
    return {"campaign_id": campaign_id, "result": dict(result)}


@mcp.tool()
def campaign_status_report(send_telegram: bool = False, chat_id: str | None = None) -> dict[str, Any]:
    """Report which campaigns are ACTIVE and PAUSED, optionally sending it to Telegram."""
    text = _campaign_report_text()
    result: dict[str, Any] = {"text": text}
    if send_telegram:
        telegram_result = _telegram_send_message(text, chat_id)
        result["telegram_message_id"] = telegram_result.get("result", {}).get("message_id")
    return result


@mcp.tool()
def get_ads_insights(
    since: str | None = None,
    until: str | None = None,
    level: Literal["account", "campaign", "adset", "ad"] = "ad",
    fields: str | None = None,
    breakdowns: str | None = None,
    time_increment: int = 1,
    limit: int = 100,
    csv_output: str | None = None,
) -> dict[str, Any]:
    """Fetch Meta Ads Insights rows and optionally write them to CSV."""
    account = _ad_account()
    since_value, until_value = _date_range(since, until)
    params: dict[str, Any] = {
        "level": level,
        "time_range": {"since": since_value, "until": until_value},
        "time_increment": time_increment,
        "limit": limit,
    }
    selected_breakdowns = _split_csv(breakdowns)
    if selected_breakdowns:
        params["breakdowns"] = selected_breakdowns

    rows = [
        _flatten_actions(dict(row))
        for row in account.get_insights(fields=_fields(fields, DEFAULT_FIELDS), params=params)
    ]
    result: dict[str, Any] = {
        "since": since_value,
        "until": until_value,
        "level": level,
        "row_count": len(rows),
        "rows": rows,
    }
    if csv_output:
        result["csv_path"] = _write_csv(rows, csv_output)
    return result


@mcp.tool()
def send_telegram_message(text: str, chat_id: str | None = None) -> dict[str, Any]:
    """Send a plain Telegram message using TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID."""
    result = _telegram_send_message(text, chat_id)
    return {"message_id": result.get("result", {}).get("message_id")}


if __name__ == "__main__":
    mcp.run()
