import asyncio
import time
import hmac
import hashlib
from typing import Optional, Tuple

import aiohttp
from aiohttp import (
    ClientConnectorError,
    ClientHttpProxyError,
    ClientProxyConnectionError,
)
from yarl import URL

BASE_URL = "https://contract.mexc.com"


def _headers(api_key: str, api_secret: str) -> dict:
    ts = str(int(time.time() * 1000))

    msg = api_key + ts
    sign = hmac.new(
        api_secret.encode(),
        msg.encode(),
        hashlib.sha256
    ).hexdigest()

    return {
        "ApiKey": api_key,
        "Request-Time": ts,
        "Signature": sign,
    }


def _normalize_proxy(proxy: str) -> Tuple[bool, Optional[str]]:
    """
    Validate and normalize proxy string to a form aiohttp understands.
    Returns (True, normalized_proxy) on success or (False, error_message) on failure.
    """
    candidate = proxy.strip()

    # If scheme is missing (e.g. host:port), default to http
    if "://" not in candidate:
        candidate = f"http://{candidate}"

    try:
        parsed = URL(candidate)
    except ValueError as exc:
        return False, f"Invalid proxy format: {exc}"

    if not parsed.host or not parsed.port:
        return False, "Invalid proxy format: expected host:port"

    if parsed.scheme not in {"http", "https"}:
        return False, f"Unsupported proxy scheme: {parsed.scheme}"

    return True, str(parsed)


async def _probe_proxy_http(normalized_proxy: str) -> Tuple[bool, str | None]:
    """Perform a real HTTP probe through the proxy to verify responsiveness."""
    probe_url = f"{BASE_URL}/api/v1/ping"
    timeout = aiohttp.ClientTimeout(total=5)

    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(probe_url, proxy=normalized_proxy) as resp:
                if resp.status != 200:
                    return (
                        False,
                        f"Прокси не отвечает/блокирует запросы или медленный (>5s). Код ответа: {resp.status}",
                    )

                try:
                    payload = await resp.json()
                except Exception:
                    text = await resp.text()
                    return False, f"Прокси вернул мусор вместо JSON. Ответ: {text[:200]}"

                if payload.get("success") is True:
                    return True, None

                return False, (
                    "Прокси отвечает, но не удалось выполнить ping через него: "
                    f"{payload.get('code')}: {payload.get('message')}"
                )
    except asyncio.TimeoutError:
        return False, "Прокси не отвечает/блокирует запросы или медленный (>5s). Ошибка: TimeoutError"
    except ClientHttpProxyError as exc:
        return False, f"Прокси отклонил соединение: {exc}"
    except Exception as exc:  # noqa: BLE001
        return False, f"Прокси не отвечает/блокирует запросы или медленный (>5s). Ошибка: {exc!r}"


async def validate_proxy(proxy: str) -> Tuple[bool, str | None]:
    """
    Public helper to validate and probe a proxy before saving/using it.

    Returns (True, normalized_proxy) if the proxy is valid and reachable,
    otherwise (False, error_message).
    """
    ok, normalized = _normalize_proxy(proxy)
    if not ok:
        return False, normalized

    ok, probe_error = await _probe_proxy_http(normalized)
    if not ok:
        return False, probe_error

    return True, normalized


async def _signed_get(
    api_key: str,
    api_secret: str,
    path: str,
    proxy: str | None = None,
):
    """
    Запрос к MEXC.
    Если указан proxy — запрос идёт ЧЕРЕЗ него.
    Любая ошибка сети/прокси = (False, "Proxy/network error: ...")
    """
    headers = _headers(api_key, api_secret)
    url = BASE_URL + path

    timeout = aiohttp.ClientTimeout(total=10)

    # Готовим параметры для запроса
    request_kwargs: dict = {"headers": headers}
    if proxy:
        ok, normalized = await validate_proxy(proxy)
        if not ok:
            return False, normalized

        # Прокси прокидываем как есть — ты уже валидируешь формат в bot.py
        request_kwargs["proxy"] = normalized

    async with aiohttp.ClientSession(timeout=timeout) as s:
        try:
            async with s.get(url, **request_kwargs) as r:
                text = await r.text()

                try:
                    data = await r.json()
                except Exception:
                    # Если с прокси пришла кривая страница / html — тоже считаем ошибкой
                    return False, f"Bad JSON: {text}"
        except ClientProxyConnectionError as e:
            return False, f"Proxy/network error: cannot connect to proxy ({e!r})"
        except ClientConnectorError as e:
            return False, f"Proxy/network error: cannot connect to host ({e!r})"
        except Exception as e:
            # Любая ошибка соединения = проблема прокси / сети
            return False, f"Proxy/network error: {e!r}"

    if data.get("success") is True and data.get("code") == 0:
        return True, data.get("data")

    return False, f"{data.get('code')}: {data.get('message')}"


async def test_futures_keys(
    api_key: str,
    api_secret: str,
    proxy: str | None = None,
):
    """
    Проверка API-ключей (и прокси, если он передан).
    В bot.py ты вызываешь:
        ok, resp = await test_futures_keys(api_key, api_secret, proxy)
    """
    return await _signed_get(
        api_key,
        api_secret,
        "/api/v1/private/account/asset/USDT",
        proxy=proxy,
    )
