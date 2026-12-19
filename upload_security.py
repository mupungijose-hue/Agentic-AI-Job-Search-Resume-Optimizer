from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from werkzeug.exceptions import BadRequest, UnsupportedMediaType
from werkzeug.utils import secure_filename

@contextmanager
def temporary_resumes(files):
    files = list(files)
    if not files or len(files) > 5 or any(not f or not f.filename for f in files):
        raise BadRequest('Select between one and five resumes.')
    with TemporaryDirectory(prefix='resume_') as directory:
        saved = []
        for file in files:
            name = secure_filename(file.filename)
            ext = Path(name).suffix.lower()
            if ext not in ('.pdf', '.docx'):
                raise UnsupportedMediaType('Only PDF and DOCX files are supported.')
            header = file.stream.read(8)
            file.stream.seek(0)
            if not (header.startswith(b'%PDF-') if ext == '.pdf' else header.startswith(b'PK\x03\x04')):
                raise UnsupportedMediaType('Invalid resume file signature.')
            path = Path(directory) / (uuid4().hex + ext)
            file.save(path)
            saved.append((name, str(path)))
        yield saved
