"""Persistent request history and pandas analytics, independent of Qt.

CSV stores exact input strings (including empty strings, NA and newlines).
A short, cross-process file lock protects read/modify/replace operations.
Unreadable history is reported, never silently reset or overwritten.
"""

from contextlib import contextmanager
import csv
from dataclasses import dataclass
from datetime import datetime
import errno
import json
import os
from pathlib import Path
import re
import time
from uuid import UUID, uuid4
import pandas as pd

from qr_app.services.files import write_bytes

DEFAULT_HISTORY_PATH = Path(__file__).resolve().parents[2] / "data" / "generation_history.csv"
COLUMNS = ["timestamp", "id", "text", "version", "ecc_level", "mask", "options",
           "success", "input_bytes", "error"]


class HistoryError(Exception):
    """The history could not be safely read or written."""


@contextmanager
def _writer_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(path.suffix + ".lock").open("a+b") as stream:
        if os.name == "nt":
            import msvcrt
            # Windows can lock byte zero of an empty file. Existing nonempty
            # lock files use the same offset, so both formats interoperate.
            stream.seek(0)
            while True:
                try:
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError as exc:
                    if exc.errno not in (errno.EACCES, errno.EAGAIN, errno.EWOULDBLOCK):
                        raise
                    time.sleep(0.05)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream.fileno(), fcntl.LOCK_UN)


class HistoryStore:
    def __init__(self, path: Path = DEFAULT_HISTORY_PATH):
        self.path = Path(path).expanduser().resolve()

    def read(self) -> pd.DataFrame:
        if not self.path.exists():
            return pd.DataFrame(columns=COLUMNS, dtype=str)
        try:
            frame = pd.read_csv(self.path, dtype=str, keep_default_na=False, encoding="utf-8", engine="python")
            self._validate(frame)
            return frame
        except (OSError, ValueError, pd.errors.ParserError) as exc:
            raise HistoryError(f"Unable to read history. Check the file format and permissions: {self.path}\n{exc}") from exc

    @staticmethod
    def _validate(frame: pd.DataFrame) -> None:
        if list(frame.columns) != COLUMNS:
            raise ValueError("History CSV columns do not match the expected schema.")
        if frame.isna().any().any() or frame["id"].duplicated().any():
            raise ValueError("History has missing fields or duplicate IDs.")
        for row in frame.to_dict("records"):
            UUID(row["id"])
            stamp = datetime.fromisoformat(row["timestamp"])
            if stamp.tzinfo is None:
                raise ValueError("History timestamps must include a UTC offset.")
            if row["success"] not in ("true", "false"):
                raise ValueError("Invalid generation success value.")
            # Failed requests can have an empty ECC field when automatic selection did not finish.
            if row["ecc_level"] not in ("L", "M", "Q", "H") and not (row["ecc_level"] == "" and row["success"] == "false"):
                raise ValueError("Invalid ECC level.")
            if row["version"] == "":
                if row["success"] == "true":
                    raise ValueError("Successful generation requires a QR version.")
            elif not 1 <= int(row["version"]) <= 40:
                raise ValueError("Invalid QR version.")
            if row["mask"] == "":
                if row["success"] == "true":
                    raise ValueError("Successful generation requires an actual mask.")
            elif not 0 <= int(row["mask"]) <= 7:
                raise ValueError("Invalid QR version or mask.")
            if row["input_bytes"] and int(row["input_bytes"]) < 0:
                raise ValueError("Invalid input byte count.")
            if not isinstance(json.loads(row["options"]), dict):
                raise ValueError("Options must be a JSON object.")

    def record(self, text: str, *, successful: bool, timestamp: str,
               options: dict, error: str = "", version: int | None = 1,
               ecc_level: str | None = "L", mask: int | None = 0) -> str:
        request_id = str(uuid4())
        try:
            byte_count = str(len(text.encode("iso-8859-1")))
        except UnicodeEncodeError:
            byte_count = ""
        row = {"timestamp": timestamp, "id": request_id, "text": text,
               "version": "" if version is None else str(version), "ecc_level": ecc_level or "", "mask": "" if mask is None else str(mask),
               "options": json.dumps(options, ensure_ascii=False, sort_keys=True),
               "success": "true" if successful else "false", "input_bytes": byte_count,
               "error": error}
        try:
            with _writer_lock(self.path):
                frame = pd.concat([self.read(), pd.DataFrame([row], columns=COLUMNS)], ignore_index=True)
                self._validate(frame)
                write_bytes(self.path, frame.to_csv(index=False, lineterminator="\n", quoting=csv.QUOTE_ALL).encode("utf-8"))
        except (OSError, ValueError) as exc:
            raise HistoryError(f"Unable to save history (the file may be in use): {self.path}\n{exc}") from exc
        return request_id


@dataclass
class HistorySummary:
    total: int
    succeeded: int
    failed: int
    ecc_counts: pd.Series
    daily: pd.DataFrame


def summarize(frame: pd.DataFrame) -> HistorySummary:
    """Count requests, using each timestamp's recorded local calendar date."""
    succeeded = int(frame["success"].eq("true").sum())
    ecc_counts = frame.groupby("ecc_level").size().reindex(["L", "M", "Q", "H"], fill_value=0)
    unresolved = int(frame["ecc_level"].eq("").sum())
    if unresolved:
        ecc_counts.loc["Unresolved"] = unresolved
    if frame.empty:
        daily = pd.DataFrame(columns=["true", "false"], dtype=int)
    else:
        daily = (frame.assign(date=frame["timestamp"].str[:10])
                 .groupby(["date", "success"]).size().unstack(fill_value=0)
                 .reindex(columns=["true", "false"], fill_value=0).sort_index())
    return HistorySummary(len(frame), succeeded, len(frame) - succeeded, ecc_counts, daily)


# Older releases stored these rendered errors in the CSV rather than error codes.
_LEGACY_ERRORS = {
    "颜色需要使用 #RRGGBB 格式，例如 #000000。": "Use #RRGGBB for colours, for example #000000.",
    "反色或同色会降低扫描可靠性；请使用深色模块、浅色背景。":
        "Inverted or identical colours reduce scan reliability. Use dark modules on a light background.",
    "导出尺寸应为每模块 4–64 像素。": "Export resolution must be 4–64 pixels per module.",
    "二维码四周必须保留 4–12 个模块的空白边界。": "Keep a quiet zone of 4–12 modules on every side.",
    "外边框选项必须为布尔值。": "The outer frame setting must be a boolean.",
}


def history_error_text(value: str) -> str:
    """Display historical application errors in English without rewriting saved records."""
    if value in _LEGACY_ERRORS:
        return _LEGACY_ERRORS[value]
    capacity_prefix = "容量不足 / "
    capacity_suffix = " 请缩短输入，或在允许范围内选择更高版本/更低纠错等级。"
    if value.startswith(capacity_prefix + "Capacity exceeded:") and value.endswith(capacity_suffix):
        detail = value.removeprefix(capacity_prefix).removesuffix(capacity_suffix)
        return (detail + " Shorten the input, or choose a higher version / lower correction level "
                "within the supported range.")
    contrast = re.fullmatch(r"对比度过低（([0-9]+[.][0-9]{2}:1)）；请加深模块或调亮背景，达到本程序的 4.5:1 下限。", value)
    if contrast:
        return (f"Contrast is too low ({contrast[1]}). Darken the modules or lighten the background "
                "to meet the app's 4.5:1 minimum.")
    return value
