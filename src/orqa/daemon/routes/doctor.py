from fastapi import APIRouter

from orqa.daemon.doctor import doctor_report

router = APIRouter(prefix="/doctor", tags=["doctor"])


@router.get("")
def doctor() -> dict:
    return doctor_report()