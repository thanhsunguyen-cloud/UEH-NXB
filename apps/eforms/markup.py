"""Cú pháp soạn nội dung mẫu (BTV sửa trên Portal) và bộ dựng khối để xuất Word / bản in.

Quy ước cho người soạn (hiển thị ngay trên trang sửa mẫu):

- ``{{ten_tac_pham}}``            ô điền; ô có sẵn trong danh sách thì tự lấy từ hồ sơ.
- ``{{so_phieu|Số phiếu duyệt}}`` ô điền tay, phần sau dấu ``|`` là nhãn hiển thị.
- ``{{y_kien|Ý kiến|dai}}``       ô điền nhiều dòng.
- ``# Dòng``     căn giữa, in đậm.        ``## Dòng``  tiêu đề mục, in đậm.
- ``- Dòng``     gạch đầu dòng.            ``_Dòng_``   cả dòng in nghiêng.
- ``**chữ**``    in đậm trong dòng.        ``[ký]``     chừa khoảng trống để ký.
- ``| a | b |``  các dòng liền nhau thành bảng (dòng đầu là tiêu đề); ``<br>`` xuống dòng trong ô.
- Ô chữ ký: các cột ngăn bằng dòng ``---``, các hàng ngăn bằng dòng ``===``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

BLANK = "……………………"

PLACEHOLDER_RE = re.compile(
    r"\{\{\s*([a-z][a-z0-9_]*)\s*(?:\|\s*([^|{}]*?)\s*)?(?:\|\s*(dai)\s*)?\}\}"
)
ANY_BRACES_RE = re.compile(r"\{\{(.*?)\}\}")
BOLD_RE = re.compile(r"\*\*(.+?)\*\*")
SIGN_MARK = "[ký]"
# Portal không lưu số CCCD/CMND: không cho đặt ô điền cho các thông tin này.
FORBIDDEN_KEY_PARTS = ("cccd", "cmnd", "can_cuoc", "cancuoc", "chung_minh")


@dataclass
class FieldSpec:
    key: str
    label: str
    long: bool = False


@dataclass
class Seg:
    """Một đoạn chữ trong dòng: chữ mẫu, giá trị đã điền hoặc chỗ trống."""

    text: str
    bold: bool = False
    kind: str = "text"  # text | value | blank


@dataclass
class Block:
    kind: str  # para | center | heading | bullet | italic | sign | table
    segs: list[Seg] = field(default_factory=list)
    rows: list[list[list[list[Seg]]]] = field(default_factory=list)  # bảng: hàng → ô → dòng → seg


@dataclass
class SignColumn:
    lines: list[tuple[str, list[Seg]]]  # (kiểu dòng: bold | italic | normal | sign, segs)
    align_left: bool = False


# ---------------------------------------------------------------------------
# Ô điền
# ---------------------------------------------------------------------------


def iter_placeholders(text: str):
    for m in PLACEHOLDER_RE.finditer(text or ""):
        yield m.group(1), (m.group(2) or "").strip(), bool(m.group(3))


def invalid_placeholders(text: str) -> list[str]:
    """Các ``{{...}}`` sai cú pháp (để báo lỗi khi BTV lưu mẫu)."""
    bad = []
    for m in ANY_BRACES_RE.finditer(text or ""):
        if not PLACEHOLDER_RE.fullmatch(m.group(0)):
            bad.append(m.group(0))
    return bad


def forbidden_keys(text: str) -> list[str]:
    return sorted(
        {k for k, _l, _d in iter_placeholders(text) if any(p in k for p in FORBIDDEN_KEY_PARTS)}
    )


def extract_fields(texts: list[str], labels: dict[str, str] | None = None) -> list[FieldSpec]:
    """Danh sách ô điền theo thứ tự xuất hiện, không trùng; nhãn ưu tiên nhãn ghi trong mẫu."""
    labels = labels or {}
    seen: dict[str, FieldSpec] = {}
    for text in texts:
        for key, label, long in iter_placeholders(text):
            spec = seen.get(key)
            if spec is None:
                seen[key] = FieldSpec(key, label or labels.get(key) or _humanize(key), long)
            else:
                if label and spec.label in (labels.get(key), _humanize(key)):
                    spec.label = label
                spec.long = spec.long or long
    return list(seen.values())


def _humanize(key: str) -> str:
    text = key.replace("_", " ").strip()
    return text[:1].upper() + text[1:]


# ---------------------------------------------------------------------------
# Thay giá trị vào dòng
# ---------------------------------------------------------------------------


def segments(line: str, values: dict[str, str]) -> list[Seg]:
    """Tách một dòng thành các đoạn (đậm / giá trị / chỗ trống)."""
    out: list[Seg] = []
    pos = 0
    for m in BOLD_RE.finditer(line):
        out.extend(_fill(line[pos : m.start()], values, bold=False))
        out.extend(_fill(m.group(1), values, bold=True))
        pos = m.end()
    out.extend(_fill(line[pos:], values, bold=False))
    return [s for s in out if s.text]


def _fill(text: str, values: dict[str, str], *, bold: bool) -> list[Seg]:
    out: list[Seg] = []
    pos = 0
    for m in PLACEHOLDER_RE.finditer(text):
        out.append(Seg(text[pos : m.start()], bold))
        value = (values.get(m.group(1)) or "").strip()
        out.append(Seg(value, bold, "value") if value else Seg(BLANK, bold, "blank"))
        pos = m.end()
    out.append(Seg(text[pos:], bold))
    return out


def plain(segs: list[Seg]) -> str:
    return "".join(s.text for s in segs)


def _literal_is_upper(line: str) -> bool:
    literal = PLACEHOLDER_RE.sub("", BOLD_RE.sub(r"\1", line))
    letters = [c for c in literal if c.isalpha()]
    return bool(letters) and all(c.isupper() for c in letters)


# ---------------------------------------------------------------------------
# Khối nội dung
# ---------------------------------------------------------------------------


def split_cells(row: str) -> list[str]:
    """Tách ô bảng theo dấu ``|`` nhưng bỏ qua ``|`` nằm trong ``{{...}}``."""
    inner = row.strip()[1:-1]
    cells, buf, depth, i = [], [], 0, 0
    while i < len(inner):
        two = inner[i : i + 2]
        if two == "{{":
            depth += 1
            buf.append(two)
            i += 2
            continue
        if two == "}}" and depth:
            depth -= 1
            buf.append(two)
            i += 2
            continue
        ch = inner[i]
        if ch == "|" and depth == 0:
            cells.append("".join(buf))
            buf = []
        else:
            buf.append(ch)
        i += 1
    cells.append("".join(buf))
    return cells


def parse_body(text: str, values: dict[str, str]) -> list[Block]:
    blocks: list[Block] = []
    table: list[str] = []

    def flush_table():
        if table:
            rows = []
            for raw in table:
                cells = [c.strip() for c in split_cells(raw)]
                rows.append([[segments(part, values) for part in c.split("<br>")] for c in cells])
            blocks.append(Block("table", rows=rows))
            table.clear()

    for raw in (text or "").splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|") and len(stripped) > 1:
            table.append(stripped)
            continue
        flush_table()
        if not stripped:
            continue
        if stripped == SIGN_MARK:
            blocks.append(Block("sign"))
        elif stripped.startswith("## "):
            blocks.append(Block("heading", segments(stripped[3:], values)))
        elif stripped.startswith("# "):
            blocks.append(Block("center", segments(stripped[2:], values)))
        elif stripped.startswith("- "):
            blocks.append(Block("bullet", segments(stripped[2:], values)))
        elif len(stripped) > 2 and stripped.startswith("_") and stripped.endswith("_"):
            blocks.append(Block("italic", segments(stripped[1:-1], values)))
        else:
            blocks.append(Block("para", segments(stripped, values)))
    flush_table()
    return blocks


def parse_lines(text: str, values: dict[str, str]) -> list[list[Seg]]:
    return [segments(line.strip(), values) for line in (text or "").splitlines() if line.strip()]


def parse_signatures(text: str, values: dict[str, str]) -> list[list[SignColumn]]:
    rows: list[list[SignColumn]] = []
    for row_text in re.split(r"(?m)^\s*===\s*$", text or ""):
        cols: list[SignColumn] = []
        for col_text in re.split(r"(?m)^\s*---\s*$", row_text):
            lines: list[tuple[str, list[Seg]]] = []
            raw_lines = [ln.strip() for ln in col_text.splitlines() if ln.strip()]
            for ln in raw_lines:
                if ln == SIGN_MARK:
                    lines.append(("sign", []))
                elif len(ln) > 2 and ln.startswith("_") and ln.endswith("_"):
                    lines.append(("italic", segments(ln[1:-1], values)))
                elif _literal_is_upper(ln):
                    lines.append(("bold", segments(ln, values)))
                else:
                    lines.append(("normal", segments(ln, values)))
            if lines:
                align_left = bool(raw_lines) and raw_lines[0].rstrip("*").endswith(":")
                cols.append(SignColumn(lines, align_left))
        if cols:
            rows.append(cols)
    return rows


@dataclass
class Document:
    """Văn bản đã thay giá trị, dùng chung cho bản Word và bản in trên trình duyệt."""

    header_left: list[list[Seg]]
    header_right: list[list[Seg]]
    place_date: list[Seg]
    title: list[list[Seg]]
    body: list[Block]
    signatures: list[list[SignColumn]]
    landscape: bool = False


def build_document(version, values: dict[str, str]) -> Document:
    return Document(
        header_left=parse_lines(version.header_left, values),
        header_right=parse_lines(version.header_right, values),
        place_date=segments(version.place_date.strip(), values) if version.place_date else [],
        title=parse_lines(version.title, values),
        body=parse_body(version.body, values),
        signatures=parse_signatures(version.signatures, values),
        landscape=version.orientation == "LANDSCAPE",
    )


def is_header_number_line(segs: list[Seg]) -> bool:
    return plain(segs).strip().lower().startswith("số")
