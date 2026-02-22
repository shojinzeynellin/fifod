from fastapi import APIRouter, Depends, HTTPException, UploadFile

from app.auth.dependencies import get_current_user
from app.models import User
from app.schemas import FileInfo
from app.services import file_service
from app.services.file_service import IMAGE_EXTENSIONS

router = APIRouter(prefix="/files", tags=["Files"])


@router.get("", response_model=list[FileInfo])
async def get_files(_: User = Depends(get_current_user)):
    """
    Return metadata for image files in the server's file directory.
    Only files with image extensions are listed (task 4.1).
    Results are cached for CACHE_FILES_TTL seconds.
    """
    return await file_service.list_files()


@router.post("", response_model=FileInfo, status_code=201)
async def upload_file(
    file: UploadFile,
    _: User = Depends(get_current_user),
):
    """
    Upload a file to the server's file directory.
    The file will then be available for attaching to devices.
    Any file type may be uploaded; only images will appear in GET /api/files.
    """
    if not file.filename:
        raise HTTPException(status_code=422, detail="File has no name.")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=422, detail="Uploaded file is empty.")

    saved = await file_service.save_upload(file.filename, data)
    return saved
