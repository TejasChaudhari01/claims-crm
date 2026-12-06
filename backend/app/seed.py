from pathlib import Path

from sqlalchemy.orm import Session

from app.auth import hash_password
from app.models import User
from app.services.import_service import import_files

SEED_USERS = [
    ("knguyen", "K. Nguyen", "analyst123"),
    ("mchen", "M. Chen", "analyst123"),
    ("jalvarez", "J. Alvarez", "analyst123"),
    ("rpatel", "R. Patel", "analyst123"),
    ("tbrooks", "T. Brooks", "analyst123"),
    ("admin", "Admin User", "admin123"),
]


def seed_users(db: Session) -> None:
    for username, full_name, password in SEED_USERS:
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            continue
        db.add(
            User(
                username=username,
                full_name=full_name,
                hashed_password=hash_password(password),
            )
        )
    db.commit()


def seed_sample_data(db: Session, data_dir: Path) -> dict | None:
    required = ["accounts.csv", "claims.csv", "payments.csv", "activities.csv"]
    if not all((data_dir / name).exists() for name in required):
        return None
    if db.query(User).count() == 0:
        seed_users(db)
    # Only auto-import when the DB has no claims yet
    from app.models import Claim

    if db.query(Claim).count() > 0:
        return None
    batch = import_files(
        db,
        accounts_csv=(data_dir / "accounts.csv").read_bytes(),
        claims_csv=(data_dir / "claims.csv").read_bytes(),
        payments_csv=(data_dir / "payments.csv").read_bytes(),
        activities_csv=(data_dir / "activities.csv").read_bytes(),
        source_label="sample-data",
    )
    from app.services.import_service import import_summary_dict

    return import_summary_dict(batch)
