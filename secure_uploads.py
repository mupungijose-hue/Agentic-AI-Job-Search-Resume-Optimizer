"""Utilities for processing untrusted resume uploads without persistent storage."""
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
import zipfile

from werkzeug.utils import secure_filename

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_FILES = 5
ALLOWED = {'.pdf', '.docx'}

class InvalidResume(ValueError):
    pass

@contextmanager
def temporary_resume(upload):
    """Validate and stage one PDF/DOCX for parsing; delete it on exit."""
    original = upload.filename or ''
    name = secure_filename(original)
    suffix = Path(name).suffix.lower()
    if not name or suffix not in ALLOWED:
        raise InvalidResume('Only PDF and DOCX resumes are allowed.')
    with TemporaryDirectory(prefix='resume-') as directory:
        path = Path(directory) / ('resume' + suffix)
        size = 0
        with path.open('xb') as target:
            while True:
                chunk = upload.stream.read(65536)
                if not chunk:
                    break
                size += len(chunk)
                if size > MAX_FILE_BYTES:
                    raise InvalidResume('Resume exceeds the 5 MB limit.')
                target.write(chunk)
        if size == 0:
            raise InvalidResume('Resume is empty.')
        with path.open('rb') as source:
            header = source.read(8)
        if suffix == '.pdf' and not header.startswith(b'%PDF-'):
            raise InvalidResume('Invalid PDF content.')
        if suffix == '.docx':
            if not zipfile.is_zipfile(path):
                raise InvalidResume('Invalid DOCX content.')
            try:
                with zipfile.ZipFile(path) as archive:
                    names = set(archive.namelist())
                    if '[Content_Types].xml' not in names or 'word/document.xml' not in names:
                        raise InvalidResume('Invalid DOCX structure.')
                    if len(names) > 1000 or sum(item.file_size for item in archive.infolist()) > 30 * 1024 * 1024:
                        raise InvalidResume('DOCX contents exceed safety limits.')
            except (zipfile.BadZipFile, OSError) as exc:
                raise InvalidResume('Invalid DOCX content.') from exc
        yield str(path)
