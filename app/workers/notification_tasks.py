import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="app.workers.notification_tasks.send_payment_notification_task")
def send_payment_notification_task(customer_email: str, subject: str, body: str):
    """Placeholder notification worker task for sending emails/webhooks asynchronously."""
    logger.info(f"Sending notification to {customer_email}: [{subject}] {body}")
    return True
