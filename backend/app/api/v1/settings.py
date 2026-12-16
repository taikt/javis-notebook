from fastapi import APIRouter, Depends
from app.core.security import get_current_user
from app.models.user import User
from pydantic import BaseModel

router = APIRouter()

class SettingsResponse(BaseModel):
    copilot_token: str | None

class UpdateCopilotTokenRequest(BaseModel):
    copilot_token: str

_user_settings: dict[str, str] = {}

@router.get("/settings", response_model=SettingsResponse)
async def get_settings(current_user: User = Depends(get_current_user)):
    token = _user_settings.get(str(current_user.id))
    return SettingsResponse(copilot_token=token)

@router.put("/settings/copilot-token", response_model=SettingsResponse)
async def update_copilot_token(
    request: UpdateCopilotTokenRequest,
    current_user: User = Depends(get_current_user)
):
    _user_settings[str(current_user.id)] = request.copilot_token
    return SettingsResponse(copilot_token=request.copilot_token)