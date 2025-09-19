# backend/app/runpod_client.py
import os
import time
import asyncio
from typing import Any, Dict, List, Optional

import httpx

RUN_BASE = "https://api.runpod.ai/v2/{eid}"
AUTH_HEADER = "Authorization"


class RunPodError(RuntimeError):
    ...


def _auth_header() -> Dict[str, str]:
    key = os.getenv("RUNPOD_API_KEY", "").strip()
    if not key:
        raise RunPodError("RUNPOD_API_KEY is empty")
    # If your endpoint expects Bearer, uncomment the next line and remove the raw one.
    # return {AUTH_HEADER: f"Bearer {key}"}
    return {AUTH_HEADER: key}  # raw key


def _stringify_output(out: Any) -> str:
    """
    Extract text from many response shapes:
    - str
    - dict with keys: text/result/content/message/output/data
    - OpenAI-style: {'choices':[{'text':...}]} or {'choices':[{'message':{'content':...}}]}
    - list of strings or dicts
    Fallback to str(out).
    """

    def from_choice_obj(co: Any) -> Optional[str]:
        if not isinstance(co, dict):
            return None
        if isinstance(co.get("text"), str) and co["text"].strip():
            return co["text"]
        msg = co.get("message")
        if isinstance(msg, dict):
            content = msg.get("content")
            if isinstance(content, str) and content.strip():
                return content
        return None

    def from_dict(d: Dict[str, Any]) -> Optional[str]:
        for k in ("text", "result", "content"):
            v = d.get(k)
            if isinstance(v, str) and v.strip():
                return v

        msg = d.get("message")
        if isinstance(msg, dict):
            content = msg.get("content")
            if isinstance(content, str) and content.strip():
                return content

        ch = d.get("choices")
        if isinstance(ch, list) and ch:
            parts: List[str] = []
            for c in ch:
                s = from_choice_obj(c)
                if isinstance(s, str) and s.strip():
                    parts.append(s)
            if parts:
                return "\n".join(parts)

        for k in ("output", "data"):
            v = d.get(k)
            if isinstance(v, (str, dict, list)):
                sv = _stringify_output(v)
                if isinstance(sv, str) and sv.strip():
                    return sv
        return None

    if out is None:
        return ""
    if isinstance(out, str):
        return out
    if isinstance(out, dict):
        s = from_dict(out)
        return s if isinstance(s, str) and s.strip() else str(out)
    if isinstance(out, (list, tuple)):
        if out and all(isinstance(x, str) for x in out):
            return "\n".join(out)
        parts: List[str] = []
        for x in out:
            if isinstance(x, dict):
                s = from_dict(x)
                if isinstance(s, str) and s.strip():
                    parts.append(s)
        return "\n".join(parts) if parts else str(out)
    return str(out)


async def invoke(prompt: str, *, timeout_s: int = 120, sync_first: bool = False) -> str:
    """
    Call a RunPod serverless endpoint with {"input":{"prompt": "..."}}
    Returns best-effort plain text.
    """
    eid = os.getenv("RUNPOD_ENDPOINT_ID", "").strip()
    if not eid:
        raise RunPodError("RUNPOD_ENDPOINT_ID is empty")

    base = RUN_BASE.format(eid=eid)
    headers = _auth_header()
    payload = {"input": {"prompt": prompt}}
    timeout = httpx.Timeout(timeout=timeout_s)

    async with httpx.AsyncClient(timeout=timeout) as client:
        # Try runsync once if requested
        if sync_first:
            try:
                r = await client.post(f"{base}/runsync", headers=headers, json=payload)
                r.raise_for_status()
                out = r.json().get("output")
                if not out:
                    raise RunPodError("runsync returned no output")
                return _stringify_output(out)
            except Exception:
                # Fall through to async job
                pass

        # Fire async job
        r = await client.post(f"{base}/run", headers=headers, json=payload)
        r.raise_for_status()
        jid = r.json().get("id")
        if not jid:
            raise RunPodError(f"/run returned no id: {r.text}")

        t0 = time.time()
        while True:
            s = await client.get(f"{base}/status/{jid}", headers=headers)
            s.raise_for_status()
            js = s.json()
            status = js.get("status")
            if status == "COMPLETED":
                return _stringify_output(js.get("output"))
            if status == "FAILED":
                raise RunPodError(f"RunPod job failed: {js}")
            if time.time() - t0 > timeout_s:
                raise RunPodError(f"RunPod timeout after {timeout_s}s")
            await asyncio.sleep(1.2)


class RunPodClient:
    """Client for interacting with RunPod serverless endpoints."""
    
    def __init__(self, endpoint_id: Optional[str] = None, api_key: Optional[str] = None):
        """Initialize the RunPod client."""
        self.endpoint_id = endpoint_id or os.getenv("RUNPOD_ENDPOINT_ID", "").strip()
        self.api_key = api_key or os.getenv("RUNPOD_API_KEY", "").strip()
        
        if not self.endpoint_id:
            raise RunPodError("RUNPOD_ENDPOINT_ID is required")
        if not self.api_key:
            raise RunPodError("RUNPOD_API_KEY is required")
    
    def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers."""
        return {AUTH_HEADER: self.api_key}
    
    def _get_base_url(self) -> str:
        """Get the base URL for the endpoint."""
        return RUN_BASE.format(eid=self.endpoint_id)
    
    async def runsync(self, prompt: str, timeout_s: int = 120) -> str:
        """Call RunPod endpoint synchronously."""
        base = self._get_base_url()
        headers = self._get_headers()
        payload = {"input": {"prompt": prompt}}
        timeout = httpx.Timeout(timeout=timeout_s)
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            r = await client.post(f"{base}/runsync", headers=headers, json=payload)
            r.raise_for_status()
            out = r.json().get("output")
            if not out:
                raise RunPodError("runsync returned no output")
            return _stringify_output(out)
    
    async def run(self, prompt: str, timeout_s: int = 120) -> str:
        """Call RunPod endpoint asynchronously with polling."""
        base = self._get_base_url()
        headers = self._get_headers()
        payload = {"input": {"prompt": prompt}}
        timeout = httpx.Timeout(timeout=timeout_s)
        
        async with httpx.AsyncClient(timeout=timeout) as client:
            # Start async job
            r = await client.post(f"{base}/run", headers=headers, json=payload)
            r.raise_for_status()
            jid = r.json().get("id")
            if not jid:
                raise RunPodError(f"/run returned no id: {r.text}")
            
            # Poll for completion
            t0 = time.time()
            while True:
                s = await client.get(f"{base}/status/{jid}", headers=headers)
                s.raise_for_status()
                js = s.json()
                status = js.get("status")
                if status == "COMPLETED":
                    return _stringify_output(js.get("output"))
                if status == "FAILED":
                    raise RunPodError(f"RunPod job failed: {js}")
                if time.time() - t0 > timeout_s:
                    raise RunPodError(f"RunPod timeout after {timeout_s}s")
                await asyncio.sleep(1.2)
    
    async def generate_text(self, prompt: str, timeout_s: int = 120, sync_first: bool = False) -> str:
        """Generate text using RunPod endpoint."""
        try:
            if sync_first:
                return await self.runsync(prompt, timeout_s)
            else:
                return await self.run(prompt, timeout_s)
        except Exception as e:
            # Fallback to async if sync fails
            if sync_first:
                return await self.run(prompt, timeout_s)
            else:
                raise e

