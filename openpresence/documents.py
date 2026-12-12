"""Local preview for common office documents. No OCR or cloud extraction."""
from io import BytesIO
from pathlib import PurePosixPath
from zipfile import ZipFile, BadZipFile

MAX_UPLOAD = 5_000_000
MAX_TEXT = 200_000
MAX_PAGES = 100
WORD_NS = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'


def preview_document(filename: str, raw: bytes) -> dict[str, str]:
    title = PurePosixPath(filename.replace('\\', '/')).name[:180]
    suffix = PurePosixPath(title).suffix.lower()
    if not raw or len(raw) > MAX_UPLOAD:
        raise ValueError('Choose a nonempty document under 5 MB.')
    if suffix in {'.txt', '.md'}:
        try:
            text = raw.decode('utf-8-sig')
        except UnicodeError:
            raise ValueError('Save this text file as UTF-8 and try again.') from None
        if '\x00' in text:
            raise ValueError('This file does not appear to be plain text.')
    elif suffix == '.docx':
        try:
            from defusedxml.ElementTree import fromstring
        except ImportError:
            raise RuntimeError('Install optional document dependencies and retry.') from None
        try:
            with ZipFile(BytesIO(raw)) as archive:
                members = archive.infolist()
                if len(members) > 1000 or sum(x.file_size for x in members) > 25_000_000:
                    raise ValueError('DOCX archive exceeds the expansion limit.')
                entry = archive.getinfo('word/document.xml')
                if entry.file_size > MAX_UPLOAD:
                    raise ValueError('DOCX content exceeds the expansion limit.')
                with archive.open(entry) as stream:
                    xml = stream.read(MAX_UPLOAD + 1)
                if len(xml) > MAX_UPLOAD:
                    raise ValueError('DOCX content exceeds the expansion limit.')
                root = fromstring(xml, forbid_dtd=True, forbid_entities=True, forbid_external=True)
                text = '\n'.join(''.join(t.text or '' for t in p.iter(WORD_NS+'t')) for p in root.iter(WORD_NS+'p'))
        except ValueError:
            raise
        except Exception:
            raise ValueError('Invalid or unsupported DOCX file.') from None
    elif suffix == '.pdf':
        try:
            from pypdf import PdfReader
        except ImportError:
            raise RuntimeError('Install optional document dependencies and retry.') from None
        try:
            reader = PdfReader(BytesIO(raw), strict=True)
            if reader.is_encrypted:
                raise ValueError('Encrypted PDFs are not supported. Export an unlocked copy you may use.')
            if len(reader.pages) > MAX_PAGES:
                raise ValueError('Import a PDF of at most 100 pages.')
            parts = []
            count = 0
            for page in reader.pages:
                part = page.extract_text() or ''
                count += len(part)
                if count > MAX_TEXT:
                    raise ValueError('Document exceeds 200,000 extracted characters.')
                parts.append(part)
            text = '\n\n'.join(parts)
        except ValueError:
            raise
        except Exception:
            raise ValueError('Invalid or unsupported PDF file.') from None
    else:
        raise ValueError('Choose a TXT, Markdown, DOCX or PDF document.')
    text = text.strip()
    if not text:
        raise ValueError('No readable text found. Scanned PDFs require OCR, which is not yet included.')
    if len(text) > MAX_TEXT:
        raise ValueError('Document exceeds 200,000 extracted characters.')
    return {'title': title, 'body': text}
