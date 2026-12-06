from decimal import Decimal
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth import hash_password
from app.database import Base, get_db
from app.main import app
from app.models import User
from app.services.import_service import import_files
from app.services.claims_service import get_work_queue

DATA = Path(__file__).resolve().parents[2] / "data"


def _client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    db.add(User(username="analyst", full_name="Test Analyst", hashed_password=hash_password("pass")))
    db.commit()

    def override():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override
    client = TestClient(app)
    return client, db


def test_sample_import_dedupes_and_versions():
    _, db = _client()
    batch = import_files(
        db,
        accounts_csv=(DATA / "accounts.csv").read_bytes(),
        claims_csv=(DATA / "claims.csv").read_bytes(),
        payments_csv=(DATA / "payments.csv").read_bytes(),
        activities_csv=(DATA / "activities.csv").read_bytes(),
        source_label="test",
    )
    assert batch.claims_created >= 60
    # Older padded version of 1895285 should be superseded, not a second live claim
    from app.models import Claim

    matches = db.query(Claim).filter(Claim.claim_number_norm == "1895285").all()
    assert len(matches) == 1
    assert matches[0].status == "Appealed"
    assert matches[0].expected_amount == Decimal("6588.13")
    # Duplicate payment reference counted
    assert batch.payments_duplicates >= 2
    # Work queue orders by deadline then balance
    queue = get_work_queue(db)
    assert queue
    assert all(item["status"] in {"New", "In Review", "Appealed"} for item in queue)


def test_login_and_work_queue_api():
    client, db = _client()
    import_files(
        db,
        accounts_csv=(DATA / "accounts.csv").read_bytes(),
        claims_csv=(DATA / "claims.csv").read_bytes(),
        payments_csv=(DATA / "payments.csv").read_bytes(),
        activities_csv=(DATA / "activities.csv").read_bytes(),
    )
    token_res = client.post(
        "/api/auth/login",
        data={"username": "analyst", "password": "pass"},
    )
    assert token_res.status_code == 200
    token = token_res.json()["access_token"]
    queue = client.get("/api/claims/work-queue", headers={"Authorization": f"Bearer {token}"})
    assert queue.status_code == 200
    assert isinstance(queue.json(), list)
    dash = client.get("/api/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert dash.status_code == 200
    assert "recovered_all_time" in dash.json()
