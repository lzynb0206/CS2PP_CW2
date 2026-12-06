"""Persistent request history and pandas analytics, independent of Qt.

CSV stores exact input strings (including empty strings, NA and newlines).
A short, cross-process file lock protects read/modify/replace operations.
Unreadable history is reported, never silently reset or overwritten.
"""

from contextlib import contextmanager
import csv
from dataclasses import dataclass
from datetime import datetime
import json
import os
from pathlib import Path
from uuid import UUID, uuid4
import pandas as pd

from qr_app.services.files import write_bytes
from qr_app.i18n import message as tr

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
            stream.seek(0, os.SEEK_END)
            if stream.tell() == 0:
                stream.write(b"0")
                stream.flush()
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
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
            raise HistoryError(tr('无法读取历史文件，请检查文件格式与权限：{p0}\n{p1}', p0=self.path, p1=exc)) from exc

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
            raise HistoryError(tr('无法保存历史记录（文件可能正被占用）：{p0}\n{p1}', p0=self.path, p1=exc)) from exc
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
