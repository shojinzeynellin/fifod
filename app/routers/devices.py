from fastapi import APIRouter, Depends, HTTPException

from app.auth.dependencies import get_current_user
from app.models import User
from app.schemas import DeviceOut
from app.services import device_service

router = APIRouter(prefix="/devices", tags=["Devices"])


@router.get("", response_model=list[DeviceOut])
async def get_devices(_: User = Depends(get_current_user)):
    """
    Fetch free and ready devices from the external device farm API.
    Requires authentication. Results are cached for CACHE_DEVICES_TTL seconds.
    """
    try:
        return await device_service.fetch_available_devices()
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=502,
            detail=f"Failed to reach external device API: {e}",
        )
