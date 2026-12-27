from fastapi import APIRouter

from orqa.daemon.config import load_config, save_config

router = APIRouter(prefix="/config", tags=["config"])


@router.get("/onboarding")
def config_onboarding() -> dict:
    return {"done": bool(load_config().get("onboardingDone", False))}


@router.post("/onboarding")
def config_onboarding_done() -> dict:
    data = load_config()
    data["onboardingDone"] = True
    save_config(data)
    return {"done": True}