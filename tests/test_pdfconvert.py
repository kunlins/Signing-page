import io
import zipfile
from pathlib import Path

from pdfconvert import (
    InvalidConversionInput,
    _decoded_zip_name,
    _is_ignored_macos_entry,
    _pdf_pack_label,
    convert_word_payload,
)


def assert_invalid_input(callback):
    try:
        callback()
    except InvalidConversionInput:
        return
    raise AssertionError("Expected InvalidConversionInput")


def test_pdf_pack_label_replaces_word_or_adds_pdf():
    assert _pdf_pack_label("Project - signing pages (word)") == "Project - signing pages (PDF)"
    assert _pdf_pack_label("Project - signing pages") == "Project - signing pages - PDF"


def test_recovers_finder_utf8_name_without_utf8_flag():
    expected = "A. 公司/签字页.docx"
    info = zipfile.ZipInfo(expected.encode("utf-8").decode("cp437"))
    info.flag_bits = 0
    assert _decoded_zip_name(info) == expected


def test_ignores_macos_metadata_entries():
    assert _is_ignored_macos_entry(("__MACOSX", "A. 公司", "._签字页.docx"))
    assert _is_ignored_macos_entry(("A. 公司", "._签字页.docx"))
    assert _is_ignored_macos_entry(("A. 公司", ".DS_Store"))
    assert not _is_ignored_macos_entry(("A. 公司", "签字页.docx"))


def test_rejects_unsupported_file_type():
    assert_invalid_input(
        lambda: convert_word_payload(b"not a word file", "notes.txt", Path("/missing/soffice"))
    )


def test_rejects_zip_without_docx():
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        archive.writestr("readme.txt", "nothing to convert")
    assert_invalid_input(
        lambda: convert_word_payload(payload.getvalue(), "pack.zip", Path("/missing/soffice"))
    )


def test_rejects_unsafe_zip_path():
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as archive:
        archive.writestr("../unsafe.docx", b"unsafe")
    assert_invalid_input(
        lambda: convert_word_payload(payload.getvalue(), "pack.zip", Path("/missing/soffice"))
    )
