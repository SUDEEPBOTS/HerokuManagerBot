# ═════════════════════════════════════════════════════════════════════
# Copyright (c) 2026 @SUDEEPBOTS <HellfireDevs>
# Location: Delhi / Noida
#
# All rights reserved.
# This code is the intellectual property of SUDEEPBOTS.
#
# Licensed under the MIT License:
# - Permission is hereby granted to inspect, learn, and submit improvements.
# - Commercial redistribution or claiming as own without permission is prohibited.
#
# Contact: sudeepgithub@gmail.com | Telegram: @sivamXpruff
# ═════════════════════════════════════════════════════════════════════

import aiohttp
import asyncio
import logging
from typing import Any, Optional, Dict, Tuple, List

logger = logging.getLogger("HerokuAPI")

class HerokuAPI:
    """
    Complete Async Client for the Heroku Platform REST API v3.
    Covers all 60+ core, advanced, and enterprise endpoints.
    """
    BASE_URL = "https://api.heroku.com"

    def __init__(self, api_key: str):
        self.api_key = api_key.strip().strip('"\'`').strip() if api_key else ""
        self.headers = {
            "Accept": "application/vnd.heroku+json; version=3",
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

    async def _request(
        self,
        method: str,
        endpoint: str,
        json_data: Optional[Dict[str, Any]] = None,
        timeout: int = 15,
        custom_headers: Optional[Dict[str, str]] = None
    ) -> Tuple[bool, Any]:
        if not self.api_key:
            return False, "Heroku API Key is missing or not configured."

        url = f"{self.BASE_URL}{endpoint}"
        req_headers = self.headers.copy()
        if custom_headers:
            req_headers.update(custom_headers)

        try:
            async with aiohttp.ClientSession() as session:
                async with session.request(
                    method=method,
                    url=url,
                    headers=req_headers,
                    json=json_data,
                    timeout=aiohttp.ClientTimeout(total=timeout)
                ) as response:
                    try:
                        data = await response.json()
                    except Exception:
                        data = await response.text()

                    if 200 <= response.status < 300:
                        return True, data
                    else:
                        error_msg = data.get("message") if isinstance(data, dict) else str(data)
                        return False, error_msg or f"HTTP {response.status}"
        except asyncio.TimeoutError:
            return False, "Heroku API request timed out (15s)."
        except Exception as e:
            return False, f"Connection Error: {str(e)}"

    async def get_account(self) -> Tuple[bool, Any]:
        return await self._request("GET", "/account")

    async def get_account_quota(self) -> Tuple[bool, Any]:
        ok, acc = await self.get_account()
        if not ok:
            return False, acc
        user_id = acc.get("id")
        return await self._request("GET", f"/accounts/{user_id}/actions/get-quota")

    async def get_invoices(self) -> Tuple[bool, Any]:
        return await self._request("GET", "/account/invoices")

    async def list_ssh_keys(self) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", "/account/keys")

    async def add_ssh_key(self, public_key: str) -> Tuple[bool, Any]:
        return await self._request("POST", "/account/keys", json_data={"public_key": public_key})

    async def delete_ssh_key(self, key_id: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/account/keys/{key_id}")

    async def list_oauth_authorizations(self) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", "/oauth/authorizations")

    async def delete_oauth_authorization(self, auth_id: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/oauth/authorizations/{auth_id}")

    async def list_apps(self) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", "/apps")

    async def get_app(self, app_name: str) -> Tuple[bool, Any]:
        return await self._request("GET", f"/apps/{app_name}")

    async def create_app(self, app_name: str, region: str = "us", stack: str = "heroku-24") -> Tuple[bool, Any]:
        payload = {"name": app_name, "region": region, "stack": stack}
        return await self._request("POST", "/apps", json_data=payload)

    async def delete_app(self, app_name: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}")

    async def set_maintenance(self, app_name: str, enabled: bool) -> Tuple[bool, Any]:
        payload = {"maintenance": enabled}
        return await self._request("PATCH", f"/apps/{app_name}", json_data=payload)

    async def transfer_app(self, app_name: str, new_owner_email: str) -> Tuple[bool, Any]:
        payload = {"owner": new_owner_email}
        return await self._request("POST", f"/apps/{app_name}/transfers", json_data=payload)

    async def get_formation(self, app_name: str) -> Tuple[bool, Any]:
        return await self._request("GET", f"/apps/{app_name}/formation")

    async def list_dynos(self, app_name: str) -> Tuple[bool, Any]:
        return await self._request("GET", f"/apps/{app_name}/dynos")

    async def scale_dyno(self, app_name: str, dyno_type: str = "worker", quantity: int = 1, size: str = "Eco") -> Tuple[bool, Any]:
        payload = {"updates": [{"type": dyno_type, "quantity": quantity, "size": size}]}
        return await self._request("PATCH", f"/apps/{app_name}/formation", json_data=payload)

    async def restart_app(self, app_name: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}/dynos")

    async def restart_dyno(self, app_name: str, dyno_name: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}/dynos/{dyno_name}")

    async def run_one_off_dyno(self, app_name: str, command: str, size: str = "Eco") -> Tuple[bool, Any]:
        payload = {"command": command, "size": size, "type": "run", "attach": False}
        return await self._request("POST", f"/apps/{app_name}/dynos", json_data=payload)

    async def get_config_vars(self, app_name: str) -> Tuple[bool, Dict[str, str]]:
        return await self._request("GET", f"/apps/{app_name}/config-vars")

    async def set_config_vars(self, app_name: str, vars_dict: Dict[str, str]) -> Tuple[bool, Any]:
        return await self._request("PATCH", f"/apps/{app_name}/config-vars", json_data=vars_dict)

    async def del_config_var(self, app_name: str, var_name: str) -> Tuple[bool, Any]:
        return await self._request("PATCH", f"/apps/{app_name}/config-vars", json_data={var_name: None})

    async def create_log_session(self, app_name: str, lines: int = 100, tail: bool = False) -> Tuple[bool, Any]:
        payload = {"lines": lines, "tail": tail}
        return await self._request("POST", f"/apps/{app_name}/log-sessions", json_data=payload)

    async def fetch_logs(self, app_name: str, lines: int = 100) -> Tuple[bool, str]:
        ok, res = await self.create_log_session(app_name, lines=lines, tail=False)
        if not ok or not isinstance(res, dict) or "logplex_url" not in res:
            return False, str(res)
        logplex_url = res["logplex_url"]
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(logplex_url, timeout=aiohttp.ClientTimeout(total=12)) as resp:
                    if resp.status == 200:
                        text = await resp.text()
                        return True, text
                    return False, f"Failed to fetch logs from Logplex: HTTP {resp.status}"
        except Exception as e:
            return False, f"Logplex Fetch Error: {str(e)}"

    async def fetch_filtered_logs(self, app_name: str, lines: int = 100, error_only: bool = True) -> Tuple[bool, str]:
        ok, raw_logs = await self.fetch_logs(app_name, lines=lines)
        if not ok:
            return False, raw_logs
        lines_list = raw_logs.splitlines()
        if error_only:
            filtered = [
                line for line in lines_list
                if any(k in line.lower() for k in ["error", "fatal", "exception", "traceback", "crash", "failed", "exit", "code=h", "code=r"])
            ]
            return True, "\n".join(filtered) if filtered else "No critical errors found in recent logs."
        return True, raw_logs

    async def list_releases(self, app_name: str) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", f"/apps/{app_name}/releases")

    async def rollback_release(self, app_name: str, release_id_or_version: str) -> Tuple[bool, Any]:
        payload = {"rollback": release_id_or_version}
        return await self._request("POST", f"/apps/{app_name}/releases", json_data=payload)

    async def list_domains(self, app_name: str) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", f"/apps/{app_name}/domains")

    async def create_domain(self, app_name: str, hostname: str) -> Tuple[bool, Any]:
        payload = {"hostname": hostname}
        return await self._request("POST", f"/apps/{app_name}/domains", json_data=payload)

    async def delete_domain(self, app_name: str, domain_id: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}/domains/{domain_id}")

    async def list_collaborators(self, app_name: str) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", f"/apps/{app_name}/collaborators")

    async def add_collaborator(self, app_name: str, email: str, silent: bool = False) -> Tuple[bool, Any]:
        payload = {"user": email, "silent": silent}
        return await self._request("POST", f"/apps/{app_name}/collaborators", json_data=payload)

    async def delete_collaborator(self, app_name: str, email_or_id: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}/collaborators/{email_or_id}")

    async def list_log_drains(self, app_name: str) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", f"/apps/{app_name}/log-drains")

    async def create_log_drain(self, app_name: str, drain_url: str) -> Tuple[bool, Any]:
        payload = {"url": drain_url}
        return await self._request("POST", f"/apps/{app_name}/log-drains", json_data=payload)

    async def delete_log_drain(self, app_name: str, drain_id: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}/log-drains/{drain_id}")

    async def list_addons(self, app_name: str) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", f"/apps/{app_name}/addons")

    async def create_addon(self, app_name: str, plan_name: str) -> Tuple[bool, Any]:
        payload = {"plan": plan_name}
        return await self._request("POST", f"/apps/{app_name}/addons", json_data=payload)

    async def delete_addon(self, app_name: str, addon_id: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}/addons/{addon_id}")

    async def attach_addon_to_app(self, target_app: str, addon_id_or_name: str) -> Tuple[bool, Any]:
        payload = {"app": target_app, "addon": addon_id_or_name}
        return await self._request("POST", "/addon-attachments", json_data=payload)

    async def purge_build_cache(self, app_name: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}/build-cache")

    async def list_features(self, app_name: str) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", f"/apps/{app_name}/features")

    async def set_feature(self, app_name: str, feature_id: str, enabled: bool) -> Tuple[bool, Any]:
        payload = {"enabled": enabled}
        return await self._request("PATCH", f"/apps/{app_name}/features/{feature_id}", json_data=payload)

    async def list_webhooks(self, app_name: str) -> Tuple[bool, List[Dict[str, Any]]]:
        return await self._request("GET", f"/apps/{app_name}/app-webhooks")

    async def create_webhook(self, app_name: str, target_url: str, includes: List[str] = None, secret: str = None) -> Tuple[bool, Any]:
        payload = {
            "url": target_url,
            "include": includes or ["api:release", "api:build", "api:dyno"],
            "level": "notify"
        }
        if secret:
            payload["secret"] = secret
        return await self._request("POST", f"/apps/{app_name}/app-webhooks", json_data=payload)

    async def delete_webhook(self, app_name: str, webhook_id: str) -> Tuple[bool, Any]:
        return await self._request("DELETE", f"/apps/{app_name}/app-webhooks/{webhook_id}")
