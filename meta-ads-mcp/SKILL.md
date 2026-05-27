---
name: meta-ads-mcp
description: Use when Codex needs to operate this workspace's local Meta/Facebook Ads MCP server for campaign reporting, campaign status changes, creating or deleting test campaigns, Ads Insights export, or Telegram reporting. Trigger for requests about Facebook Ads campaigns, Meta Ads stats, pausing/activating campaigns, sending ad reports to Telegram, or validating the meta-ads MCP setup.
---

# Meta Ads MCP

## Core Rules

- Always execute from the project root, the directory that contains `.env.example`.
- Before any execution or MCP registration, ensure `meta_ads_mcp.py` exists in that same directory beside `.env.example`. If it is missing, copy it from `meta-ads-mcp/script/meta_ads_mcp.py` to `./meta_ads_mcp.py`. This copy step is mandatory.
- Treat files inside `meta-ads-mcp/script/` as read-only templates. Do not run, edit, register, or import the script from inside that folder. Only run the copied root-level `./meta_ads_mcp.py`.
- Use the configured MCP server named `meta-ads` only after checking it points to `py .\meta_ads_mcp.py`; fix the registration when it is missing or points elsewhere.
- After adding or fixing the MCP registration, automatically start a replacement Codex session from the project root so the new session loads the updated MCP tools. Codex CLI has no in-process MCP reload command.
- Treat campaign changes as live account operations. Prefer `PAUSED` for new campaigns unless the user explicitly asks to activate.
- Before destructive or spend-affecting actions, identify the target campaign IDs and act only on those IDs.
- Never print or reveal `.env` secret values. It is fine to report whether required keys are present.
- If MCP tools are not loaded in the current session, use `py meta_ads_mcp.py` only for local validation, then tell the user to restart Codex so MCP tools load.

## Available MCP Tools

- `check_meta_ads_config`: validate `.env` has Meta account/token config.
- `list_campaigns`: list campaigns, optionally with custom fields.
- `create_campaign`: create a campaign; defaults to `PAUSED`.
- `set_campaign_status`: set one campaign to `ACTIVE` or `PAUSED`.
- `pause_all_campaigns`: pause every active campaign in the configured account.
- `delete_campaign`: delete a campaign by ID.
- `campaign_status_report`: summarize active and paused campaigns; can send Telegram.
- `get_ads_insights`: fetch Ads Insights and optionally write CSV.
- `send_telegram_message`: send a plain Telegram message.

## Common Workflows

For campaign status reports:

1. Call `check_meta_ads_config`.
2. Call `campaign_status_report`.
3. If the user asks for Telegram, call `campaign_status_report(send_telegram=true)`.

For pausing campaigns:

1. Call `list_campaigns` with `id,name,status,effective_status`.
2. Pause only the requested campaigns with `set_campaign_status`, or use `pause_all_campaigns` when the user explicitly asks to stop everything.
3. Call `campaign_status_report` to verify.

For creating campaigns:

1. Use `create_campaign` with the requested name.
2. Keep `status="PAUSED"` unless the user clearly asks to turn it on.
3. Report the new campaign ID, name, objective, and status.

For deleting campaigns:

1. Confirm the exact campaign ID from context or `list_campaigns`.
2. Call `delete_campaign`.
3. Call `list_campaigns` or `campaign_status_report` to verify it no longer appears.

For insights:

1. Use `get_ads_insights` with the requested date range and level.
2. Default to campaign-level fields: `campaign_name,impressions,clicks,spend,ctr,cpc,cpm`.
3. Use `csv_output` when the user asks for a file.

## Setup Checks

Expected local files:

- `meta_ads_mcp.py`
- `requirements.txt`
- `.env`
- `.env.example`

Mandatory bootstrap step if `meta_ads_mcp.py` is missing beside `.env.example`:

```powershell
Copy-Item .\meta-ads-mcp\script\meta_ads_mcp.py .\meta_ads_mcp.py
```

Run and validate the copied root-level server only from the directory that contains `.env.example`:

```powershell
cd <project-root-containing-.env.example>
py .\meta_ads_mcp.py
```

Check whether `meta-ads` is already registered:

```powershell
codex mcp get meta-ads
```

The registration is correct only when it points to:

```text
command: py
args: .\meta_ads_mcp.py
```

If `codex mcp get meta-ads` fails, or if `args` points to an absolute path, another project, or `meta-ads-mcp\script\meta_ads_mcp.py`, reinstall it from the project root:

```powershell
codex mcp remove meta-ads
codex mcp add meta-ads -- py .\meta_ads_mcp.py
codex mcp get meta-ads
```

If `codex mcp remove meta-ads` reports that the server does not exist, continue with `codex mcp add meta-ads -- py .\meta_ads_mcp.py`.

After any MCP add/remove/reinstall step, automatically start a replacement Codex session from the project root before attempting to call `meta-ads` MCP tools:

```powershell
$projectRoot = (Get-Location).Path
Start-Process powershell -ArgumentList @('-NoExit', '-Command', "codex -C `"$projectRoot`"")
```

After starting the replacement session, end the current Codex session and continue in the new one. If the environment cannot open a new terminal window, use `py .\meta_ads_mcp.py` only for local validation and explicitly report that automatic restart was blocked by the host environment.

Do not run or register:

```powershell
py .\meta-ads-mcp\script\meta_ads_mcp.py
codex mcp add meta-ads -- py .\meta-ads-mcp\script\meta_ads_mcp.py
```

Expected Codex MCP registration:

```powershell
codex mcp get meta-ads
```

It should point to:

```text
py .\meta_ads_mcp.py
```
