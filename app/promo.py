from pathlib import Path
from typing import Optional
import random

from openpyxl import load_workbook

TIERS = (10, 15, 20)

def load_codes_from_file(path: str) -> list[str]:
    p = Path(path)
    if not p.exists():
        return []
    if p.suffix.lower() in (".xlsx", ".xlsm", ".xltx", ".xltm"):
        return load_codes_from_xlsx(str(p))

    raw = p.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in raw if line.strip()]

def load_codes_from_xlsx(path: str) -> list[str]:
    """
    Читает промокоды из Excel.

    Ожидаемые колонки (как в ваших таблицах):
      - "Идентификатор" (код)
      - "Активность" (1/0) — опционально

    Если заголовков нет — берём колонку A со 2 строки.
    """
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb.active

    first = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
    headers = [str(c).strip() if c is not None else "" for c in first]

    def find_col(*names: str) -> Optional[int]:
        for idx, h in enumerate(headers):
            if not h:
                continue
            for n in names:
                if h.lower() == n.lower():
                    return idx
        return None

    code_col = find_col("Идентификатор", "Identifier", "Code")
    active_col = find_col("Активность", "Active")

    if code_col is None:
        code_col = 0
        active_col = None

    codes: list[str] = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row:
            continue
        code_val = row[code_col] if code_col < len(row) else None
        if code_val is None:
            continue

        code = str(code_val).strip()
        if not code or code.lower() in ("none", "nan"):
            continue

        if active_col is not None and active_col < len(row):
            a = row[active_col]
            if a not in (1, "1", True):
                continue

        codes.append(code)

    # Убираем дубликаты, сохраняя порядок
    seen = set()
    uniq: list[str] = []
    for c in codes:
        if c in seen:
            continue
        seen.add(c)
        uniq.append(c)
    return uniq

def pick_tier_with_available(available: dict[int, int]) -> Optional[int]:
    candidates = [t for t, n in available.items() if n > 0]
    if not candidates:
        return None
    return random.choice(candidates)