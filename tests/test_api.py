import uuid

import pytest


@pytest.mark.asyncio
async def test_create_payment(client, api_headers, payment_body, idempotency_key):
    headers = {**api_headers, "Idempotency-Key": idempotency_key}
    response = await client.post("/api/v1/payments", json=payment_body, headers=headers)

    assert response.status_code == 202
    data = response.json()
    assert "payment_id" in data
    assert data["status"] == "pending"
    assert "created_at" in data


@pytest.mark.asyncio
async def test_create_payment_idempotency(client, api_headers, payment_body, idempotency_key):
    headers = {**api_headers, "Idempotency-Key": idempotency_key}

    response1 = await client.post("/api/v1/payments", json=payment_body, headers=headers)
    response2 = await client.post("/api/v1/payments", json=payment_body, headers=headers)

    assert response1.status_code == 202
    assert response2.status_code == 202
    assert response1.json()["payment_id"] == response2.json()["payment_id"]


@pytest.mark.asyncio
async def test_create_payment_missing_idempotency_key(client, api_headers, payment_body):
    response = await client.post("/api/v1/payments", json=payment_body, headers=api_headers)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_payment_invalid_currency(client, api_headers, idempotency_key):
    headers = {**api_headers, "Idempotency-Key": idempotency_key}
    body = {
        "amount": "100.50",
        "currency": "GBP",
        "webhook_url": "https://example.com/webhook",
    }
    response = await client.post("/api/v1/payments", json=body, headers=headers)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_get_payment(client, api_headers, payment_body, idempotency_key):
    headers = {**api_headers, "Idempotency-Key": idempotency_key}
    create_response = await client.post("/api/v1/payments", json=payment_body, headers=headers)
    payment_id = create_response.json()["payment_id"]

    response = await client.get(f"/api/v1/payments/{payment_id}", headers=api_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == payment_id
    assert data["amount"] == "100.50"
    assert data["currency"] == "RUB"
    assert data["status"] == "pending"
    assert data["idempotency_key"] == idempotency_key


@pytest.mark.asyncio
async def test_get_payment_not_found(client, api_headers):
    fake_id = str(uuid.uuid4())
    response = await client.get(f"/api/v1/payments/{fake_id}", headers=api_headers)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_auth_missing_api_key(client, payment_body, idempotency_key):
    headers = {"Idempotency-Key": idempotency_key}
    response = await client.post("/api/v1/payments", json=payment_body, headers=headers)
    assert response.status_code == 422  # Missing required header


@pytest.mark.asyncio
async def test_auth_invalid_api_key(client, payment_body, idempotency_key):
    headers = {"X-API-Key": "wrong-key", "Idempotency-Key": idempotency_key}
    response = await client.post("/api/v1/payments", json=payment_body, headers=headers)
    assert response.status_code == 401
