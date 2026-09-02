from __future__ import annotations

import io
import os
import re
import shutil
import stat
import subprocess
import tempfile
import uuid
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


MAX_UPLOAD_BYTES = 200 * 1024 * 1024
MAX_DOCX_FILES = 300
MAX_UNCOMPRESSED_BYTES = 750 * 1024 * 1024
CONVERSION_TIMEOUT_SECONDS = 180


class ConversionError(RuntimeError):
    pass


class ConversionUnavailableError(ConversionError):
    pass


class InvalidConversionInput(ConversionError):
    pass


@dataclass(frozen=True)
class ConversionResult:
    content: bytes
    filename: str
    media_type: str
    converted_files: int


def find_soffice() -> Path | None:
    configured = os.environ.get("SOFFICE_PATH", "").strip()
    candidates = [
        configured,
        shutil.which("soffice") or "",
        shutil.which("libreoffice") or "",
        "/Applications/LibreOffice.app/Contents/MacOS/soffice",
        "/usr/local/bin/soffice",
        "/opt/homebrew/bin/soffice",
        "/usr/bin/soffice",
    ]

    for variable in ("PROGRAMFILES", "PROGRAMFILES(X86)"):
        root = os.environ.get(variable, "").strip()
        if root:
            candidates.append(str(Path(root) / "LibreOffice" / "program" / "soffice.exe"))

    for raw in candidates:
        if not raw:
            continue
        path = Path(raw).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            return path
    return None


def converter_status() -> dict[str, str | bool]:
    engine = find_soffice()
    if engine:
        return {
            "available": True,
            "engine": "LibreOffice",
            "message": "转换服务可用；文件只在本机临时处理。",
        }
    return {
        "available": False,
        "engine": "",
        "message": "未找到 LibreOffice。安装后即可在本机转换 Word 和 ZIP 文件包。",
    }


def _clean_upload_name(filename: str) -> str:
    name = Path((filename or "").replace("\\", "/")).name.strip()
    if not name:
        raise InvalidConversionInput("无法识别上传文件名。")
    return name


def _safe_zip_parts(name: str) -> tuple[str, ...] | None:
    normalized = name.replace("\\", "/")
    path = PurePosixPath(normalized)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise InvalidConversionInput("ZIP 中包含不安全的文件路径。")
    if normalized.endswith("/"):
        return None
    return path.parts


def _is_symlink(info: zipfile.ZipInfo) -> bool:
    return stat.S_ISLNK(info.external_attr >> 16)


def _decoded_zip_name(info: zipfile.ZipInfo) -> str:
    """Recover UTF-8 names from Finder ZIPs that omitted the UTF-8 flag."""
    name = info.filename
    if info.flag_bits & 0x800:
        return name
    try:
        return name.encode("cp437").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return name


def _is_ignored_macos_entry(parts: tuple[str, ...]) -> bool:
    return "__MACOSX" in parts or any(
        part == ".DS_Store" or part.startswith("._") for part in parts
    )


def _pdf_pack_label(stem: str) -> str:
    label = re.sub(r"(?i)\(\s*word\s*\)", "(PDF)", stem)
    label = re.sub(r"(?i)\bword\b", "PDF", label)
    if label == stem and "pdf" not in label.casefold():
        label += " - PDF"
    return label.strip() or "PDF signing pack"


def _convert_docx_file(source: Path, output_dir: Path, engine: Path, runtime_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    profile = runtime_dir / "profiles" / uuid.uuid4().hex
    home = runtime_dir / "home" / uuid.uuid4().hex
    temp = runtime_dir / "tmp" / uuid.uuid4().hex
    profile.mkdir(parents=True, exist_ok=True)
    home.mkdir(parents=True, exist_ok=True)
    temp.mkdir(parents=True, exist_ok=True)

    command = [
        str(engine),
        "--headless",
        "--nologo",
        "--nodefault",
        "--nofirststartwizard",
        f"-env:UserInstallation={profile.resolve().as_uri()}",
        "--convert-to",
        "pdf:writer_pdf_Export",
        "--outdir",
        str(output_dir),
        str(source),
    ]
    environment = os.environ.copy()
    environment["HOME"] = str(home)
    environment["TMPDIR"] = str(temp)

    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=CONVERSION_TIMEOUT_SECONDS,
            env=environment,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ConversionError(f"转换 {source.name} 超时，请检查文件是否损坏或被加密。") from exc

    expected = output_dir / f"{source.stem}.pdf"
    if completed.returncode != 0 or not expected.is_file() or expected.stat().st_size == 0:
        detail = (completed.stderr or completed.stdout or "未知转换错误").strip()
        if len(detail) > 500:
            detail = detail[:500] + "…"
        raise ConversionError(f"无法转换 {source.name}：{detail}")
    return expected


def _validate_payload(payload: bytes) -> None:
    if not payload:
        raise InvalidConversionInput("请选择需要转换的 Word 文件或 ZIP 文件包。")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise InvalidConversionInput("文件过大；单次转换上限为 200 MB。")


def convert_word_payload(payload: bytes, filename: str, soffice_path: Path | None = None) -> ConversionResult:
    _validate_payload(payload)
    upload_name = _clean_upload_name(filename)
    suffix = Path(upload_name).suffix.casefold()
    if suffix not in {".docx", ".zip"}:
        raise InvalidConversionInput("仅支持 .docx 文件或包含 .docx 的 .zip 文件包。")

    engine = soffice_path or find_soffice()
    if not engine:
        raise ConversionUnavailableError(
            "未找到 LibreOffice。请先安装 LibreOffice，或通过 SOFFICE_PATH 指定 soffice 程序位置。"
        )

    with tempfile.TemporaryDirectory(prefix="signing-word-to-pdf-") as temp_name:
        runtime_dir = Path(temp_name)
        input_dir = runtime_dir / "input"
        output_dir = runtime_dir / "output"
        input_dir.mkdir()
        output_dir.mkdir()

        if suffix == ".docx":
            source = input_dir / upload_name
            source.write_bytes(payload)
            converted = _convert_docx_file(source, output_dir, engine, runtime_dir)
            return ConversionResult(
                content=converted.read_bytes(),
                filename=f"{Path(upload_name).stem}.pdf",
                media_type="application/pdf",
                converted_files=1,
            )

        try:
            archive = zipfile.ZipFile(io.BytesIO(payload))
        except zipfile.BadZipFile as exc:
            raise InvalidConversionInput("ZIP 文件无法打开或已经损坏。") from exc

        entries: list[tuple[zipfile.ZipInfo, tuple[str, ...]]] = []
        total_size = 0
        with archive:
            for info in archive.infolist():
                parts = _safe_zip_parts(_decoded_zip_name(info))
                if parts is None or _is_symlink(info) or _is_ignored_macos_entry(parts):
                    continue
                if Path(parts[-1]).name.startswith("~$") or Path(parts[-1]).suffix.casefold() != ".docx":
                    continue
                total_size += info.file_size
                if total_size > MAX_UNCOMPRESSED_BYTES:
                    raise InvalidConversionInput("ZIP 解压后的 Word 文件过大。")
                entries.append((info, parts))

            if not entries:
                raise InvalidConversionInput("ZIP 中没有找到可转换的 .docx 文件。")
            if len(entries) > MAX_DOCX_FILES:
                raise InvalidConversionInput(f"单次最多转换 {MAX_DOCX_FILES} 个 Word 文件。")

            first_parts = {parts[0] for _, parts in entries if len(parts) > 1}
            has_common_root = len(first_parts) == 1 and all(len(parts) > 1 for _, parts in entries)
            pack_stem = _pdf_pack_label(Path(upload_name).stem)
            output_buffer = io.BytesIO()

            with zipfile.ZipFile(output_buffer, "w", zipfile.ZIP_DEFLATED) as result_zip:
                for info, parts in entries:
                    relative_parts = parts[1:] if has_common_root else parts
                    source = input_dir.joinpath(*relative_parts)
                    source.parent.mkdir(parents=True, exist_ok=True)
                    source.write_bytes(archive.read(info))

                    converted = _convert_docx_file(
                        source,
                        output_dir.joinpath(*relative_parts[:-1]),
                        engine,
                        runtime_dir,
                    )
                    pdf_relative = PurePosixPath(*relative_parts).with_suffix(".pdf")
                    archive_name = str(PurePosixPath(pack_stem) / pdf_relative)
                    result_zip.writestr(archive_name, converted.read_bytes())

            return ConversionResult(
                content=output_buffer.getvalue(),
                filename=f"{pack_stem}.zip",
                media_type="application/zip",
                converted_files=len(entries),
            )
