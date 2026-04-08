from __future__ import annotations

import csv
import time
from dataclasses import dataclass
from pathlib import Path

from src.config import settings


@dataclass
class TimerResult:
    result: object
    elapsed_ms: float


def timed(callable_obj, *args, **kwargs) -> TimerResult:
    start = time.perf_counter()
    result = callable_obj(*args, **kwargs)
    elapsed_ms = (time.perf_counter() - start) * 1000
    return TimerResult(result=result, elapsed_ms=elapsed_ms)


def append_metric_row(file_name: str, row: dict[str, object]) -> Path:
    settings.metrics_dir.mkdir(parents=True, exist_ok=True)
    target = settings.metrics_dir / file_name
    exists = target.exists()
    with target.open("a", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(row.keys()))
        if not exists:
            writer.writeheader()
        writer.writerow(row)
    return target
