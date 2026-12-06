from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import ImportSummary
from app.services.import_service import import_files, import_summary_dict

router = APIRouter(prefix="/api/imports", tags=["imports"])


@router.post("", response_model=ImportSummary)
async def upload_import(
    accounts: UploadFile | None = File(default=None),
    claims: UploadFile | None = File(default=None),
    payments: UploadFile | None = File(default=None),
    activities: UploadFile | None = File(default=None),
    source_label: str = Form(default="upload"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not any([accounts, claims, payments, activities]):
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Upload at least one CSV file")

    async def _bytes(file: UploadFile | None) -> bytes | None:
        if file is None:
            return None
        return await file.read()

    batch = import_files(
        db,
        accounts_csv=await _bytes(accounts),
        claims_csv=await _bytes(claims),
        payments_csv=await _bytes(payments),
        activities_csv=await _bytes(activities),
        user=current_user,
        source_label=source_label,
    )
    return import_summary_dict(batch)
