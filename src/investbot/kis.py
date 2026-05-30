from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from .config import PROJECT_ROOT, settings
from .data import ensure_db

TOKEN_CACHE_PATH = PROJECT_ROOT / "data" / "kis_access_token.json"


class KISConfigurationError(RuntimeError):
    pass


@dataclass(frozen=True)
class KISAccount:
    cano: str
    product_code: str


def _require_config() -> None:
    missing = []
    if not settings.kis_app_key:
        missing.append("KIS_APP_KEY")
    if not settings.kis_app_secret:
        missing.append("KIS_APP_SECRET")
    if not settings.kis_account_no:
        missing.append("KIS_ACCOUNT_NO")
    if missing:
        raise KISConfigurationError(f"Missing KIS settings: {', '.join(missing)}")


def parse_account() -> KISAccount:
    _require_config()
    raw = (settings.kis_account_no or "").replace("-", "").strip()
    product = settings.kis_account_product_code.strip()
    if len(raw) >= 10 and product == "01":
        return KISAccount(cano=raw[:8], product_code=raw[8:10])
    if len(raw) >= 8:
        return KISAccount(cano=raw[:8], product_code=product)
    raise KISConfigurationError("KIS_ACCOUNT_NO must include at least the 8-digit account number.")


def issue_access_token() -> str:
    _require_config()
    cached = _read_token_cache()
    if cached:
        return cached
    response = requests.post(
        f"{settings.kis_base_url.rstrip('/')}/oauth2/tokenP",
        headers={"content-type": "application/json"},
        json={
            "grant_type": "client_credentials",
            "appkey": settings.kis_app_key,
            "appsecret": settings.kis_app_secret,
        },
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    token = data.get("access_token")
    if not token:
        raise RuntimeError(f"KIS token response did not include access_token: {data}")
    token_value = str(token)
    expires_in = int(data.get("expires_in", 60 * 60 * 20))
    _write_token_cache(token_value, expires_in)
    return token_value


def _read_token_cache() -> str | None:
    try:
        if not TOKEN_CACHE_PATH.exists():
            return None
        data = json.loads(TOKEN_CACHE_PATH.read_text(encoding="utf-8"))
        expires_at = datetime.fromisoformat(data["expires_at"])
        if expires_at <= datetime.now(timezone.utc) + timedelta(minutes=5):
            return None
        return str(data["access_token"])
    except Exception:
        return None


def _write_token_cache(token: str, expires_in: int) -> None:
    TOKEN_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=max(expires_in - 300, 60))
    TOKEN_CACHE_PATH.write_text(
        json.dumps({"access_token": token, "expires_at": expires_at.isoformat()}),
        encoding="utf-8",
    )
    TOKEN_CACHE_PATH.chmod(0o600)


def domestic_balance() -> dict[str, Any]:
    account = parse_account()
    token = issue_access_token()
    response = requests.get(
        f"{settings.kis_base_url.rstrip('/')}/uapi/domestic-stock/v1/trading/inquire-balance",
        headers={
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {token}",
            "appkey": settings.kis_app_key or "",
            "appsecret": settings.kis_app_secret or "",
            "tr_id": "VTTC8434R",
            "custtype": "P",
        },
        params={
            "CANO": account.cano,
            "ACNT_PRDT_CD": account.product_code,
            "AFHR_FLPR_YN": "N",
            "OFL_YN": "",
            "INQR_DVSN": "01",
            "UNPR_DVSN": "01",
            "FUND_STTL_ICLD_YN": "N",
            "FNCG_AMT_AUTO_RDPT_YN": "N",
            "PRCS_DVSN": "00",
            "CTX_AREA_FK100": "",
            "CTX_AREA_NK100": "",
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def balance_frames() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    result = domestic_balance()
    positions = pd.DataFrame(result.get("output1", []) or [])
    summary = pd.DataFrame(result.get("output2", []) or [])
    meta = {
        "rt_cd": result.get("rt_cd"),
        "msg_cd": result.get("msg_cd"),
        "msg1": str(result.get("msg1", "")).strip(),
    }
    return positions, summary, meta


def domestic_quote(symbol: str) -> dict[str, Any]:
    _require_config()
    token = issue_access_token()
    response = requests.get(
        f"{settings.kis_base_url.rstrip('/')}/uapi/domestic-stock/v1/quotations/inquire-price",
        headers={
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {token}",
            "appkey": settings.kis_app_key or "",
            "appsecret": settings.kis_app_secret or "",
            "tr_id": "FHKST01010100",
            "custtype": "P",
        },
        params={
            "FID_COND_MRKT_DIV_CODE": "J",
            "FID_INPUT_ISCD": symbol,
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def _hashkey(payload: dict[str, str]) -> str:
    response = requests.post(
        f"{settings.kis_base_url.rstrip('/')}/uapi/hashkey",
        headers={
            "content-type": "application/json; charset=utf-8",
            "appkey": settings.kis_app_key or "",
            "appsecret": settings.kis_app_secret or "",
        },
        json=payload,
        timeout=30,
    )
    response.raise_for_status()
    data = response.json()
    return str(data.get("HASH") or data.get("hash") or "")


def domestic_order(symbol: str, side: str, quantity: int, price: int, order_type: str = "00") -> dict[str, Any]:
    if side not in {"buy", "sell"}:
        raise ValueError("side must be buy or sell")
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    if price < 0:
        raise ValueError("price must be non-negative")

    account = parse_account()
    token = issue_access_token()
    payload = {
        "CANO": account.cano,
        "ACNT_PRDT_CD": account.product_code,
        "PDNO": symbol,
        "ORD_DVSN": order_type,
        "ORD_QTY": str(quantity),
        "ORD_UNPR": str(price),
    }
    tr_id = "VTTC0802U" if side == "buy" else "VTTC0801U"
    response = requests.post(
        f"{settings.kis_base_url.rstrip('/')}/uapi/domestic-stock/v1/trading/order-cash",
        headers={
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {token}",
            "appkey": settings.kis_app_key or "",
            "appsecret": settings.kis_app_secret or "",
            "tr_id": tr_id,
            "custtype": "P",
            "hashkey": _hashkey(payload),
        },
        json=payload,
        timeout=30,
    )
    result = response.json()
    log_kis_order(symbol, side, quantity, price, order_type, result)
    response.raise_for_status()
    return result


def overseas_quote(symbol: str, exchange: str = "NAS") -> dict[str, Any]:
    _require_config()
    token = issue_access_token()
    response = requests.get(
        f"{settings.kis_base_url.rstrip('/')}/uapi/overseas-price/v1/quotations/price",
        headers={
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {token}",
            "appkey": settings.kis_app_key or "",
            "appsecret": settings.kis_app_secret or "",
            "tr_id": "HHDFS00000300",
            "custtype": "P",
        },
        params={
            "AUTH": "",
            "EXCD": exchange,
            "SYMB": symbol.upper(),
        },
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def overseas_stock_order(
    symbol: str,
    side: str,
    quantity: int,
    price: float,
    exchange: str = "NASD",
    order_type: str = "00",
) -> dict[str, Any]:
    if side not in {"buy", "sell"}:
        raise ValueError("side must be buy or sell")
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    if price <= 0:
        raise ValueError("price must be positive")

    account = parse_account()
    token = issue_access_token()
    tr_id = "VTTT1002U" if side == "buy" else "VTTT1006U"
    payload = {
        "CANO": account.cano,
        "ACNT_PRDT_CD": account.product_code,
        "OVRS_EXCG_CD": exchange,
        "PDNO": symbol.upper(),
        "ORD_QTY": str(quantity),
        "OVRS_ORD_UNPR": f"{price:.2f}",
        "CTAC_TLNO": "",
        "MGCO_APTM_ODNO": "",
        "SLL_TYPE": "" if side == "buy" else "00",
        "ORD_SVR_DVSN_CD": "0",
        "ORD_DVSN": order_type,
    }
    response = requests.post(
        f"{settings.kis_base_url.rstrip('/')}/uapi/overseas-stock/v1/trading/order",
        headers={
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {token}",
            "appkey": settings.kis_app_key or "",
            "appsecret": settings.kis_app_secret or "",
            "tr_id": tr_id,
            "custtype": "P",
            "hashkey": _hashkey(payload),
        },
        json=payload,
        timeout=30,
    )
    result = response.json()
    log_kis_order(symbol.upper(), f"us_{side}", quantity, int(round(price * 100)), order_type, result)
    response.raise_for_status()
    return result


def overseas_option_quote(series_code: str) -> dict[str, Any]:
    _require_config()
    token = issue_access_token()
    response = requests.get(
        f"{settings.kis_base_url.rstrip('/')}/uapi/overseas-futureoption/v1/quotations/opt-price",
        headers={
            "content-type": "application/json; charset=utf-8",
            "authorization": f"Bearer {token}",
            "appkey": settings.kis_app_key or "",
            "appsecret": settings.kis_app_secret or "",
            "tr_id": "HHDFO55010000",
            "custtype": "P",
        },
        params={"SRS_CD": series_code},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def ensure_kis_order_db() -> None:
    conn = ensure_db()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS kis_mock_orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price INTEGER NOT NULL,
            order_type TEXT NOT NULL,
            rt_cd TEXT,
            msg_cd TEXT,
            msg1 TEXT,
            response TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def log_kis_order(
    symbol: str,
    side: str,
    quantity: int,
    price: int,
    order_type: str,
    response: dict[str, Any],
) -> None:
    ensure_kis_order_db()
    conn = ensure_db()
    conn.execute(
        """
        INSERT INTO kis_mock_orders(created_at, symbol, side, quantity, price, order_type, rt_cd, msg_cd, msg1, response)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            symbol,
            side,
            quantity,
            price,
            order_type,
            str(response.get("rt_cd", "")),
            str(response.get("msg_cd", "")),
            str(response.get("msg1", "")),
            str(response),
        ),
    )
    conn.commit()
    conn.close()


def kis_order_history(limit: int = 20) -> pd.DataFrame:
    ensure_kis_order_db()
    conn = ensure_db()
    frame = pd.read_sql_query(
        """
        SELECT id, created_at, symbol, side, quantity, price, order_type, rt_cd, msg_cd, msg1
        FROM kis_mock_orders
        ORDER BY id DESC
        LIMIT ?
        """,
        conn,
        params=(limit,),
    )
    conn.close()
    return frame
