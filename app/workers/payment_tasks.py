import asyncio
import uuid
import logging
from celery import shared_task
from sqlalchemy import select
from datetime import datetime, timezone
import redis

from app.core.config import settings
from app.database.session import AsyncSessionLocal
from app.modules.payment_plans.repository import PaymentPlanRepository
from app.modules.payments.repository import PaymentRepository
from app.modules.payments.service import PaymentService
from app.common.utils import calculate_next_payment_date

logger = logging.getLogger(__name__)


async def _async_find_due_payment_plans():
    async with AsyncSessionLocal() as session:
        plan_repo = PaymentPlanRepository(session)
        payment_repo = PaymentRepository(session)
        
        due_plans = await plan_repo.get_due_plans()
        logger.info(f"Found {len(due_plans)} due payment plans to schedule.")

        for plan in due_plans:
            try:
                # 1. Create Payment in SCHEDULED status
                payment = await payment_repo.create(
                    organization_id=plan.organization_id,
                    customer_id=plan.customer_id,
                    payment_plan_id=plan.id,
                    amount=plan.amount,
                    currency=plan.currency,
                    scheduled_at=datetime.now(timezone.utc),
                    provider=plan.provider,
                )

                # 2. Advance plan's next_payment_at
                new_next_date = calculate_next_payment_date(
                    plan.next_payment_at, plan.frequency, plan.interval
                )
                await plan_repo.update(plan, next_payment_at=new_next_date)
                await session.commit()

                # 3. Enqueue payment execution task
                process_payment_task.delay(str(payment.id))
            except Exception as e:
                await session.rollback()
                logger.error(f"Failed to schedule payment for plan {plan.id}: {str(e)}")


@shared_task(name="app.workers.payment_tasks.find_due_payment_plans_task")
def find_due_payment_plans_task():
    """Celery Beat task scanning due payment plans."""
    asyncio.run(_async_find_due_payment_plans())


async def _async_process_payment(payment_id_str: str):
    payment_id = uuid.UUID(payment_id_str)
    async with AsyncSessionLocal() as session:
        payment_service = PaymentService(session)
        await payment_service.execute_payment(payment_id)
        await session.commit()


@shared_task(
    name="app.workers.payment_tasks.process_payment_task",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    exponential_backoff=True,
)
def process_payment_task(self, payment_id_str: str):
    """Worker task executing individual payment with Redis distributed lock."""
    redis_client = redis.Redis.from_url(settings.REDIS_URL)
    lock_key = f"lock:payment:{payment_id_str}"
    
    # Acquire Redis lock with 300s TTL
    acquired = redis_client.set(lock_key, "locked", nx=True, ex=300)
    if not acquired:
        logger.warning(f"Payment {payment_id_str} is currently locked by another worker. Skipping.")
        return

    try:
        asyncio.run(_async_process_payment(payment_id_str))
    except Exception as exc:
        logger.error(f"Payment execution failed for {payment_id_str}: {str(exc)}")
        # Exponential backoff retry for transient failures
        raise self.retry(exc=exc)
    finally:
        try:
            redis_client.delete(lock_key)
        except Exception:
            pass
