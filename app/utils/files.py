import os
import time
import json
from pathlib import Path
from typing import Iterable, Tuple, Optional
from PIL import Image
from werkzeug.utils import secure_filename
from flask import current_app

PHOTO_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
RESUME_EXTENSIONS = {"pdf", "doc", "docx"}
CERTIFICATE_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}
ID_DOCUMENT_EXTENSIONS = {"pdf", "png", "jpg", "jpeg"}

# File size limits in bytes
FILE_SIZE_LIMITS = {
    "photo": 2 * 1024 * 1024,      # 2MB
    "id_document": 5 * 1024 * 1024, # 5MB
    "resume": 10 * 1024 * 1024,    # 10MB
    "certificate": 5 * 1024 * 1024  # 5MB
}


def allowed_file(filename: str, category: str) -> bool:
    """Return True if filename extension is allowed for the given category."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    if category == "photo":
        return ext in PHOTO_EXTENSIONS
    if category == "resume":
        return ext in RESUME_EXTENSIONS
    if category == "certificate":
        return ext in CERTIFICATE_EXTENSIONS
    if category == "id_document":
        return ext in ID_DOCUMENT_EXTENSIONS
    return False


def validate_file_size(file_storage, category: str) -> bool:
    """Check if uploaded file size is within limits."""
    if not file_storage:
        return False
    
    # Get file size by seeking to end
    file_storage.seek(0, 2)  # Seek to end
    size = file_storage.tell()
    file_storage.seek(0)  # Reset to beginning
    
    limit = FILE_SIZE_LIMITS.get(category, 5 * 1024 * 1024)  # Default 5MB
    return size <= limit


def build_storage_paths() -> Tuple[Path, Path, Path, Path]:
    base = Path(current_app.config.get("UPLOAD_FOLDER", "static/uploads"))
    photos = base / "photos"
    resumes = base / "resumes"
    certs = base / "certificates"
    ids = base / "id_documents"
    for p in (photos, resumes, certs, ids):
        p.mkdir(parents=True, exist_ok=True)
    return photos, resumes, certs, ids


def unique_filename(user_id: int, original: str) -> str:
    base = secure_filename(original)
    ts = int(time.time())
    return f"user_{user_id}_{ts}_{base}"[:180]  # truncate for safety


def save_image(file_storage, user_id: int, make_thumbnail: bool = True) -> Tuple[str, Optional[str]]:
    """Save an uploaded image; optionally create a 256x256 thumbnail.
    Returns (main_filename, thumb_filename or None).
    """
    photos_dir, _, _, _ = build_storage_paths()
    filename = unique_filename(user_id, file_storage.filename)
    dest = photos_dir / filename
    file_storage.save(dest)

    thumb_name = None
    if make_thumbnail:
        try:
            with Image.open(dest) as img:
                img.thumbnail((256, 256))
                thumb_name = f"thumb_{filename}"
                img.save(photos_dir / thumb_name)
        except Exception as e:
            current_app.logger.warning(f"Thumbnail generation failed: {e}")
            thumb_name = None
    return filename, thumb_name


def save_generic(file_storage, user_id: int, category: str) -> str:
    photos_dir, resumes_dir, certs_dir, ids_dir = build_storage_paths()
    filename = unique_filename(user_id, file_storage.filename)
    if category == "resume":
        dest = resumes_dir / filename
    elif category == "certificate":
        dest = certs_dir / filename
    elif category == "id_document":
        dest = ids_dir / filename
    else:
        raise ValueError("Unsupported category for generic save")
    file_storage.save(dest)
    return filename


def delete_existing(filename: str, category: str):
    if not filename:
        return
    photos_dir, resumes_dir, certs_dir, ids_dir = build_storage_paths()
    mapping = {
        "photo": photos_dir,
        "resume": resumes_dir,
        "certificate": certs_dir,
        "id_document": ids_dir,
    }
    folder = mapping.get(category)
    if not folder:
        return
    try:
        path = folder / filename
        if path.exists():
            path.unlink()
    except Exception as e:
        current_app.logger.warning(f"Failed to delete {filename}: {e}")


def file_url(category: str, filename: str) -> str:
    if not filename:
        return ""
    if category == "photo":
        return f"/uploads/photos/{filename}"
    if category == "resume":
        return f"/uploads/resumes/{filename}"
    if category == "certificate":
        return f"/uploads/certificates/{filename}"
    if category == "id_document":
        return f"/uploads/id_documents/{filename}"
    return ""


def append_certificate(profile, new_filename: str):
    certs = profile.certificates
    certs.append(new_filename)
    profile.certificates = certs


def remove_certificate(profile, filename: str):
    certs = [c for c in profile.certificates if c != filename]
    profile.certificates = certs


def save_upload_file(file_storage, category: str, filename_prefix: str) -> str:
    """Save an uploaded file for company/admin use.
    
    Args:
        file_storage: The uploaded file object
        category: Type of file (company_logos, company_docs, etc.)
        filename_prefix: Prefix for the filename (e.g., "company_1_logo")
        
    Returns:
        str: The filename of the saved file
    """
    # Create appropriate uploads directory based on category
    base = Path(current_app.config.get("UPLOAD_FOLDER", "static/uploads"))
    target_dir = base / category
    target_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate unique filename with prefix
    original_filename = secure_filename(file_storage.filename)
    timestamp = int(time.time())
    filename = f"{filename_prefix}_{timestamp}_{original_filename}"[:180]
    dest = target_dir / filename
    
    # Save the file
    file_storage.save(dest)
    
    return filename

