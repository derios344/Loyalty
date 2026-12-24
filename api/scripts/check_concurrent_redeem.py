"""Lanza 5 canjes simultáneos por todo el saldo: solo uno debe prosperar.

Requiere la API en :8000 y el motor en :8080.
"""

from concurrent.futures import ThreadPoolExecutor

import httpx

BASE = "http://127.0.0.1:8000/api"
EMAIL = "race@example.com"
PASSWORD = "clave12345"


def main() -> None:
    # Si el comercio ya existe, el registro responde 409 y se ignora.
    httpx.post(
        f"{BASE}/auth/register",
        json={"name": "Race Test", "email": EMAIL, "password": PASSWORD},
    )
    token = httpx.post(
        f"{BASE}/auth/login", data={"username": EMAIL, "password": PASSWORD}
    ).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    customer = httpx.post(
        f"{BASE}/customers", json={"name": "Cliente Carrera"}, headers=headers
    ).json()
    cid = customer["id"]

    purchase = httpx.post(
        f"{BASE}/customers/{cid}/purchases",
        json={"amount_cents": 500_000},
        headers=headers,
    ).json()
    balance = purchase["balance"]
    print(f"saldo inicial: {balance}")

    def redeem(_: int) -> int:
        response = httpx.post(
            f"{BASE}/customers/{cid}/redeem",
            json={"points": balance, "reason": "race"},
            headers=headers,
            timeout=30,
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = sorted(pool.map(redeem, range(5)))

    final = httpx.get(f"{BASE}/customers/{cid}", headers=headers).json()["balance"]
    print("respuestas:", codes)
    print("saldo final:", final)
    assert codes.count(201) == 1, "más de un canje prosperó: hay una condición de carrera"
    assert final == 0
    print("OK: solo un canje se aplicó")


if __name__ == "__main__":
    main()