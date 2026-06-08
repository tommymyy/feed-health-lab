"""Generate an Excel template for logging Douyin feed records.

Features:
- Dropdown picklists for platform, user_action, source_mode, user_mood
- Pre-formatted headers, frozen top row, auto-filter
- Timestamp column with quick-fill instructions
- 200 pre-numbered rows ready for data entry
"""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, numbers
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from pathlib import Path

# ── Constants ─────────────────────────────────────────────────────────────

HEADERS = [
    "id",
    "platform",
    "timestamp",
    "title",
    "url",
    "creator",
    "user_action",
    "source_mode",
    "user_note",
    "user_mood",
    "watch_or_read_duration",
]

# Dropdown options
PLATFORMS = "douyin, bilibili, xiaohongshu, weibo, zhihu, wechat, toutiao, other"
ACTIONS = "watched, liked, saved, shared, searched, ignored, manually_logged"
SOURCE_MODES = "passive_feed, active_search, subscription, friend_share, external_link"
MOODS = "calm, curious, anxious, bored, motivated, tired, inspired, guilty, hopeful, angry, neutral, restless"

# Column widths
COL_WIDTHS = {
    "A": 8,   # id
    "B": 14,  # platform
    "C": 18,  # timestamp
    "D": 55,  # title
    "E": 30,  # url
    "F": 18,  # creator
    "G": 16,  # user_action
    "H": 16,  # source_mode
    "I": 40,  # user_note
    "J": 14,  # user_mood
    "K": 10,  # duration
}

# ── Styles ────────────────────────────────────────────────────────────────

HEADER_FILL = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
HEADER_FONT = Font(name="Microsoft YaHei", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Microsoft YaHei", size=10)
LINK_FONT = Font(name="Microsoft YaHei", size=10, color="0563C1", underline="single")
OPTIONAL_FILL = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")  # light yellow
THIN_BORDER = Border(
    left=Side(style="thin", color="B0B0B0"),
    right=Side(style="thin", color="B0B0B0"),
    top=Side(style="thin", color="B0B0B0"),
    bottom=Side(style="thin", color="B0B0B0"),
)
TOP_ALIGN = Alignment(vertical="top", wrap_text=True)


def build_template(output_path: str = "douyin_feed_log.xlsx", n_rows: int = 200):
    wb = Workbook()
    ws = wb.active
    ws.title = "Feed Log"

    # ── Headers ────────────────────────────────────────────────────────────
    for col_idx, header in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = THIN_BORDER

    # Height for header row
    ws.row_dimensions[1].height = 28

    # ── Column widths ──────────────────────────────────────────────────────
    for col_letter, width in COL_WIDTHS.items():
        ws.column_dimensions[col_letter].width = width

    # ── Pre-fill ID column (auto-numbered) ─────────────────────────────────
    for row in range(2, n_rows + 2):
        ws.cell(row=row, column=1, value=row - 1).font = BODY_FONT
        ws.cell(row=row, column=1).alignment = Alignment(horizontal="center", vertical="top")
        ws.cell(row=row, column=1).border = THIN_BORDER

    # ── Optional field shading ─────────────────────────────────────────────
    # url(5), creator(6), user_note(9), user_mood(10), duration(11) are optional
    optional_cols = [5, 6, 9, 10, 11]
    for row in range(2, n_rows + 2):
        for col in optional_cols:
            ws.cell(row=row, column=col).fill = OPTIONAL_FILL

    # ── Data validation (dropdowns) ────────────────────────────────────────

    # Platform
    dv_platform = DataValidation(
        type="list",
        formula1=f'"{PLATFORMS}"',
        allow_blank=True,
    )
    dv_platform.error = "请从下拉列表选择平台"
    dv_platform.errorTitle = "无效平台"
    ws.add_data_validation(dv_platform)
    dv_platform.add(f"B2:B{n_rows + 1}")

    # User action
    dv_action = DataValidation(
        type="list",
        formula1=f'"{ACTIONS}"',
        allow_blank=True,
    )
    dv_action.error = "请从下拉列表选择操作"
    dv_action.errorTitle = "无效操作"
    ws.add_data_validation(dv_action)
    dv_action.add(f"G2:G{n_rows + 1}")

    # Source mode
    dv_source = DataValidation(
        type="list",
        formula1=f'"{SOURCE_MODES}"',
        allow_blank=True,
    )
    dv_source.error = "请从下拉列表选择来源模式"
    dv_source.errorTitle = "无效来源"
    ws.add_data_validation(dv_source)
    dv_source.add(f"H2:H{n_rows + 1}")

    # Mood
    dv_mood = DataValidation(
        type="list",
        formula1=f'"{MOODS}"',
        allow_blank=True,
    )
    dv_mood.error = "请从下拉列表选择情绪"
    dv_mood.errorTitle = "无效情绪"
    ws.add_data_validation(dv_mood)
    dv_mood.add(f"J2:J{n_rows + 1}")

    # ── Body formatting ────────────────────────────────────────────────────
    for row in range(2, n_rows + 2):
        ws.row_dimensions[row].height = 22
        for col in range(2, len(HEADERS) + 1):
            cell = ws.cell(row=row, column=col)
            cell.font = BODY_FONT
            cell.alignment = TOP_ALIGN
            cell.border = THIN_BORDER

    # ── Freeze top row + auto-filter ───────────────────────────────────────
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:K{n_rows + 1}"

    # ── Timestamp quick-fill column (col C) — add helper comment ──────────
    ts_cell = ws.cell(row=1, column=3)
    ts_cell.comment = None  # ensure clean
    from openpyxl.comments import Comment
    ts_cell.comment = Comment(
        "快捷键填入当前时间：\n"
        "  Ctrl+; → 日期\n"
        "  Ctrl+Shift+; → 时间\n"
        "格式：YYYY-MM-DD HH:MM",
        "Feed Health Lab"
    )
    ts_cell.comment.width = 280
    ts_cell.comment.height = 100

    # ── Add a second sheet: instructions ───────────────────────────────────
    ws2 = wb.create_sheet("使用说明")
    instructions = [
        ["Feed Health Lab — 抖音 Feed 记录模板"],
        [""],
        ["📋 怎么用"],
        ["1. 左侧打开抖音推荐页（PC版或手机投屏），右侧打开这个 Excel"],
        ["2. 刷 15-20 分钟后暂停，补记印象深的 5-10 条"],
        ["3. 每一条只需填 3 个必填列：timestamp（Ctrl+; 快捷键）、title、user_action"],
        ["4. 攒够 30-50 条后，导出 CSV → 放入 feed-health-lab/data/ → 运行 test_e2e.py"],
        [""],
        ["⚡ 快捷键"],
        ["  Ctrl+;          插入当前日期"],
        ["  Ctrl+Shift+;    插入当前时间"],
        ["  Alt+↓           打开下拉列表"],
        [""],
        ["🎯 哪些要记（信号 > 噪音）"],
        ["  ✅ 让你停下滑/点进去/看完的"],
        ["  ✅ 反复刷到的同类内容（第3条健身 = 记）"],
        ["  ✅ 看完情绪明显波动的（焦虑/愤怒/惭愧/冲动消费欲）"],
        ["  ✅ 主动搜索的"],
        ["  ❌ 纯背景音/无感划过/搞笑段子（除非出现 >5 次）"],
        [""],
        ["📂 导出为 CSV"],
        ["  文件 → 另存为 → 文件类型选 CSV UTF-8 → 保存到 feed-health-lab/data/"],
        ["  注意：只导出「Feed Log」工作表"],
        [""],
        ["🔗 项目地址: https://github.com/tommymyy/feed-health-lab"],
    ]

    # Style the instructions
    title_font = Font(name="Microsoft YaHei", size=16, bold=True, color="1F4E79")
    h2_font = Font(name="Microsoft YaHei", size=12, bold=True, color="1F4E79")
    body_font = Font(name="Microsoft YaHei", size=11)

    for r, row_data in enumerate(instructions, 1):
        for c, text in enumerate(row_data, 1):
            cell = ws2.cell(row=r, column=c, value=text)
            if r == 1:
                cell.font = title_font
            elif text.startswith("📋") or text.startswith("⚡") or text.startswith("🎯") or text.startswith("📂"):
                cell.font = h2_font
            else:
                cell.font = body_font

    ws2.column_dimensions["A"].width = 90

    # ── Save ───────────────────────────────────────────────────────────────
    # Default output to data/ directory next to this script
    out = Path(__file__).parent / output_path
    wb.save(out)
    print(f"✅ 模板已生成: {out.resolve()}")
    print(f"   → {n_rows} 行预编号 + 下拉选项 + 冻结表头")
    return str(out.resolve())


if __name__ == "__main__":
    build_template()
