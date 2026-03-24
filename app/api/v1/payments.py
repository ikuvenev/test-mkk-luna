from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db, verify_api_key
from app.schemas.payment import CreatePaymentRequest, CreatePaymentResponse, PaymentDetailResponse
from app.services.payment_service import create_payment, get_payment

router = APIRouter(prefix="/payments", tags=["payments"], dependencies=[Depends(verify_api_key)])


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=CreatePaymentResponse)
async def create_payment_endpoint(
    body: CreatePaymentRequest,
    idempotency_key: str = Header(..., alias="Idempotency-Key"),
    db: AsyncSession = Depends(get_db),
) -> CreatePaymentResponse:
    payment = await create_payment(session=db, data=body, idempotency_key=idempotency_key)
    return CreatePaymentResponse(
        payment_id=payment.id,
        status=payment.status,
        created_at=payment.created_at,
    )


@router.get("/{payment_id}", response_model=PaymentDetailResponse)
async def get_payment_endpoint(
    payment_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> PaymentDetailResponse:
    payment = await get_payment(session=db, payment_id=payment_id)
    if payment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    return PaymentDetailResponse.model_validate(payment)
