import asyncio
import pytest
import pytest_asyncio
from typing import AsyncGenerator
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.database.base import Base
from app.database.session import get_db
from app.infrastructure.providers.base import PaymentProvider
from app.infrastructure.providers.factory import get_payment_provider
from app.infrastructure.providers.mock import MockPaymentProvider
from app.main import app

# Import models so Base.metadata knows about all tables
from app.modules.users.models import User
from app.modules.organizations.models import Organization, OrganizationMembership
from app.modules.customers.models import Customer
from app.modules.payment_methods.models import PaymentMethod
from app.modules.payment_plans.models import PaymentPlan
from app.modules.payments.models import Payment, PaymentAttempt, IdempotencyKey
from app.modules.webhooks.models import WebhookEvent
from app.modules.audit_logs.models import AuditLog

# SQLite in-memory engine for async pytest
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    bind=test_engine, class_=AsyncSession, expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(autouse=True)
async def prepare_database():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    async with TestingSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    async def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture
def mock_provider() -> MockPaymentProvider:
    return MockPaymentProvider()
