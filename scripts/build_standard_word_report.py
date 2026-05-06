from __future__ import annotations

import csv
import json
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


PROJECT_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = PROJECT_ROOT / "reports"
METRICS_DIR = PROJECT_ROOT / "outputs" / "metrics"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
GITHUB_URL = "https://github.com/hanhan761/JiXieGuZhangZhenDuanDaZuoYe-XiangdongHu"
OUTPUT_DOCX = REPORTS_DIR / "机械故障智能诊断报告.docx"
BLACK = RGBColor(0, 0, 0)

CODE_FILES = [
    PROJECT_ROOT / "app" / "streamlit_app.py",
    PROJECT_ROOT / "scripts" / "prepare_data.py",
    PROJECT_ROOT / "scripts" / "run_pipeline.py",
    PROJECT_ROOT / "scripts" / "make_report.py",
    PROJECT_ROOT / "scripts" / "build_standard_word_report.py",
    PROJECT_ROOT / "src" / "bearing_femto" / "__init__.py",
    PROJECT_ROOT / "src" / "bearing_femto" / "data.py",
    PROJECT_ROOT / "src" / "bearing_femto" / "features.py",
    PROJECT_ROOT / "src" / "bearing_femto" / "labeling.py",
    PROJECT_ROOT / "src" / "bearing_femto" / "modeling.py",
    PROJECT_ROOT / "src" / "bearing_femto" / "plots.py",
    PROJECT_ROOT / "src" / "bearing_femto" / "reporting.py",
    PROJECT_ROOT / "tests" / "test_core.py",
    PROJECT_ROOT / "tests" / "test_report_builder.py",
    PROJECT_ROOT / "pyproject.toml",
    PROJECT_ROOT / "requirements.txt",
]


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def fmt_float(value: str | float | int, digits: int = 3) -> str:
    try:
        return f"{float(value):.{digits}f}"
    except (TypeError, ValueError):
        return str(value)


def relative(path: Path) -> str:
    return path.relative_to(PROJECT_ROOT).as_posix()


def set_run_font(
    run,
    *,
    east_asia: str = "宋体",
    ascii_font: str = "Times New Roman",
    size: Pt | None = None,
    bold: bool | None = None,
    color: RGBColor | None = BLACK,
) -> None:
    run.font.name = ascii_font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    if size is not None:
        run.font.size = size
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def set_style_font(
    style,
    *,
    east_asia: str,
    ascii_font: str,
    size: Pt,
    bold: bool = False,
    color: RGBColor | None = BLACK,
) -> None:
    style.font.name = ascii_font
    style._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    style.font.size = size
    style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color


def init_document() -> Document:
    doc = Document()

    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.6)

    styles = doc.styles
    set_style_font(styles["Normal"], east_asia="宋体", ascii_font="Times New Roman", size=Pt(12))
    styles["Normal"].paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    styles["Normal"].paragraph_format.first_line_indent = Cm(0.74)
    styles["Normal"].paragraph_format.space_after = Pt(3)

    set_style_font(styles["Title"], east_asia="黑体", ascii_font="Times New Roman", size=Pt(22), bold=True)
    set_style_font(styles["Heading 1"], east_asia="黑体", ascii_font="Times New Roman", size=Pt(16), bold=True)
    set_style_font(styles["Heading 2"], east_asia="黑体", ascii_font="Times New Roman", size=Pt(14), bold=True)
    set_style_font(styles["Heading 3"], east_asia="黑体", ascii_font="Times New Roman", size=Pt(12), bold=True)

    if "CodeBlock" not in styles:
        code_style = styles.add_style("CodeBlock", 1)
    else:
        code_style = styles["CodeBlock"]
    set_style_font(code_style, east_asia="Consolas", ascii_font="Consolas", size=Pt(7.5))
    code_style.paragraph_format.first_line_indent = Cm(0)
    code_style.paragraph_format.left_indent = Cm(0)
    code_style.paragraph_format.right_indent = Cm(0)
    code_style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    code_style.paragraph_format.space_before = Pt(0)
    code_style.paragraph_format.space_after = Pt(0)

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(footer, "PAGE")

    return doc


def add_field(paragraph, instruction: str) -> None:
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(separate)
    run._r.append(end)


def add_text(doc: Document, text: str, *, bold: bool = False, align: int | None = None) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0.74)
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run(text)
    set_run_font(run, bold=bold)


def add_no_indent(doc: Document, text: str, *, bold: bool = False, align: int | None = None) -> None:
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    if align is not None:
        paragraph.alignment = align
    run = paragraph.add_run(text)
    set_run_font(run, bold=bold)


def add_heading(doc: Document, text: str, level: int = 1) -> None:
    paragraph = doc.add_heading(text, level=level)
    paragraph.paragraph_format.first_line_indent = Cm(0)
    paragraph.paragraph_format.space_before = Pt(6 if level == 1 else 3)
    paragraph.paragraph_format.space_after = Pt(6 if level == 1 else 3)


def add_table(doc: Document, headers: list[str], rows: list[list[str]], *, widths: list[float] | None = None) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    hdr_cells = table.rows[0].cells
    for index, header in enumerate(headers):
        cell = hdr_cells[index]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.first_line_indent = Cm(0)
        run = paragraph.add_run(header)
        set_run_font(run, east_asia="黑体", bold=True)
        if widths:
            cell.width = Cm(widths[index])

    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            cell = cells[index]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(str(value))
            set_run_font(run, size=Pt(10.5))
            if widths:
                cell.width = Cm(widths[index])

    doc.add_paragraph()


def add_caption(doc: Document, text: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    run = paragraph.add_run(text)
    set_run_font(run, east_asia="宋体", ascii_font="Times New Roman", size=Pt(10.5), bold=True)


def add_picture(doc: Document, filename: str, caption: str, *, width_cm: float = 14.2) -> None:
    path = FIGURES_DIR / filename
    if not path.exists():
        return
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.first_line_indent = Cm(0)
    run = paragraph.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    add_caption(doc, caption)


def add_cover(doc: Document) -> None:
    for _ in range(3):
        doc.add_paragraph()
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title.paragraph_format.first_line_indent = Cm(0)
    run = title.add_run("机械故障诊断大作业报告")
    set_run_font(run, east_asia="黑体", size=Pt(24), bold=True)

    subtitle = doc.add_paragraph()
    subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle.paragraph_format.first_line_indent = Cm(0)
    run = subtitle.add_run("基于 FEMTO-ST 轴承退化数据集的智能诊断、RUL 预测与迁移分析")
    set_run_font(run, east_asia="黑体", size=Pt(16), bold=True)

    doc.add_paragraph()
    info = [
        ("项目名称", "FEMTO-ST 轴承退化智能诊断项目"),
        ("报告类型", "课程大作业 / 综合实验报告"),
        ("仓库地址", GITHUB_URL),
        ("完成日期", "2026年5月6日"),
    ]
    table = doc.add_table(rows=len(info), cols=2)
    table.style = "Table Grid"
    for row_index, (key, value) in enumerate(info):
        for col_index, text in enumerate([key, value]):
            cell = table.rows[row_index].cells[col_index]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if col_index == 0 else WD_ALIGN_PARAGRAPH.LEFT
            run = paragraph.add_run(text)
            set_run_font(run, east_asia="黑体" if col_index == 0 else "宋体", bold=col_index == 0)
    doc.add_page_break()


def add_toc(doc: Document) -> None:
    add_heading(doc, "目录", 1)
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(0)
    add_field(paragraph, 'TOC \\o "1-3" \\h \\z \\u')
    doc.add_page_break()


def add_abstract(doc: Document, summary: dict) -> None:
    best_classifier = summary["best_classifier"]
    best_rul = summary["best_rul_model"]
    best_cross = summary["best_cross_condition"]
    best_few = summary["best_few_shot"]
    sample_counts = "，".join(f"{k}={v}" for k, v in summary["samples_per_bearing"].items())

    add_heading(doc, "摘要", 1)
    add_text(
        doc,
        "本文围绕 FEMTO-ST / PRONOSTIA 轴承加速退化数据集，构建了一套从原始振动信号读取、特征提取、"
        "健康阶段识别、剩余寿命预测到跨工况迁移诊断的机械故障智能诊断流程。项目以轴承全寿命退化过程为对象，"
        "不只关注单一分类准确率，而是结合波形、频谱、退化趋势、模型泛化能力和小样本适应能力进行综合分析。"
    )
    add_text(
        doc,
        f"本次全量实验读取 Learning_set 中 {summary['n_bearings']} 个训练轴承的全部加速度 CSV 文件，共生成 "
        f"{summary['n_samples']} 个样本和 {summary['n_features']} 个数值特征。样本分布为：{sample_counts}。"
        f"主评估采用工况-健康阶段组合分层留出，训练样本 {summary['primary_evaluation']['train_samples']} 个，"
        f"测试样本 {summary['primary_evaluation']['test_samples']} 个。健康阶段识别最佳模型为 "
        f"{best_classifier['model']}，Accuracy={fmt_float(best_classifier['accuracy'])}，Macro-F1={fmt_float(best_classifier['macro_f1'])}；"
        f"RUL 预测最佳模型为 {best_rul['model']}，MAE={fmt_float(best_rul['mae'])}，RMSE={fmt_float(best_rul['rmse'])}，"
        f"R2={fmt_float(best_rul['r2'])}。跨工况场景下最佳结果为 Condition {best_cross['source_condition']} 到 "
        f"Condition {best_cross['target_condition']} 的 {best_cross['method']}，Accuracy={fmt_float(best_cross['accuracy'])}；"
        f"目标域每类 {fmt_float(best_few['shots_per_class'], 0)} 个样本的小样本诊断 Accuracy={fmt_float(best_few['accuracy'])}。"
    )
    add_no_indent(doc, "关键词：机械故障诊断；FEMTO-ST；轴承退化；健康阶段识别；剩余寿命预测；迁移学习；小样本诊断", bold=True)


def add_intro(doc: Document) -> None:
    add_heading(doc, "1 绪论", 1)
    add_heading(doc, "1.1 研究背景", 2)
    add_text(
        doc,
        "滚动轴承是旋转机械中最常见、也最容易受到冲击载荷、润滑退化、装配偏差和疲劳剥落影响的关键部件。"
        "一旦轴承进入退化后期，振动冲击会快速增强，进而影响整机精度、生产连续性和运行安全。传统定期检修方式"
        "容易出现过度维护或漏检问题，因此基于状态监测数据进行故障诊断和寿命预测，是机械装备智能运维的重要方向。"
    )
    add_text(
        doc,
        "本项目选择 FEMTO-ST / PRONOSTIA 数据集作为实验对象，原因在于该数据集是典型的 run-to-failure 退化数据，"
        "能够覆盖从正常运行到失效临近的完整过程。相比只做静态故障分类，退化数据更适合分析健康指标如何随寿命变化，"
        "也更能体现 RUL 预测、跨工况泛化和目标域样本稀缺等工程问题。"
    )
    add_heading(doc, "1.2 研究内容", 2)
    add_text(
        doc,
        "报告围绕四个问题展开：第一，如何从原始加速度片段中构造能够表征退化状态的特征；第二，健康阶段识别模型"
        "在同分布评估下能达到怎样的效果；第三，归一化 RUL 预测是否能稳定拟合寿命比例；第四，当训练工况和测试工况"
        "存在转速、载荷差异时，模型性能下降的原因以及 CORAL 迁移和少量目标域样本能够带来多大改善。"
    )


def add_dataset_and_method(doc: Document, summary: dict) -> None:
    add_heading(doc, "2 数据集与任务定义", 1)
    add_heading(doc, "2.1 数据集说明", 2)
    add_text(
        doc,
        "FEMTO-ST / PRONOSTIA 数据集来源于 IEEE PHM 2012 Data Challenge，包含多个轴承在不同转速和径向载荷条件下"
        "从健康状态运行到失效的振动数据。每个加速度文件对应一个短时采样片段，包含水平与垂直两个方向的振动信号。"
        "这些片段按时间顺序排列后，可以构成轴承退化过程的离散时间序列。"
    )
    add_table(
        doc,
        ["工况", "转速", "径向载荷", "轴承编号"],
        [
            ["Condition 1", "1800 rpm", "4000 N", "Bearing1_1 至 Bearing1_7"],
            ["Condition 2", "1650 rpm", "4200 N", "Bearing2_1 至 Bearing2_7"],
            ["Condition 3", "1500 rpm", "5000 N", "Bearing3_1 至 Bearing3_3"],
        ],
        widths=[3.0, 3.0, 3.0, 6.0],
    )
    add_heading(doc, "2.2 任务定义", 2)
    add_text(
        doc,
        "由于该数据集不是预先标注内圈、外圈、滚动体等固定故障部位的数据，而是自然退化到失效的寿命数据，"
        "本报告将诊断任务定义为健康阶段识别与剩余寿命预测。健康阶段按寿命比例划分为正常、早期退化、中期退化、"
        "失效临近四类；RUL 标签采用归一化剩余寿命比例，以削弱不同轴承寿命长度差异对模型训练和评价的影响。"
    )
    add_heading(doc, "3 方法设计", 1)
    add_heading(doc, "3.1 数据预处理与特征提取", 2)
    add_text(
        doc,
        "程序按轴承目录读取 acc_*.csv 文件，保留水平与垂直方向加速度信号。对每个短时片段提取时域、频域和融合特征。"
        "时域特征包括均值、标准差、RMS、峰值、偏度、峭度、峰值因子、脉冲因子和波形因子；频域特征包括谱质心、"
        "谱带宽、主频以及低/中/高频能量占比；融合特征包括水平与垂直 RMS 比值，并保留工况转速、载荷等信息。"
        f"最终形成 {summary['n_features']} 个数值特征，用于后续分类、回归和迁移分析。"
    )
    add_heading(doc, "3.2 模型与评价指标", 2)
    add_text(
        doc,
        "健康阶段识别使用 Logistic Regression、SVM、Random Forest、Gradient Boosting 和 MLP 进行对比。"
        "RUL 预测使用 Random Forest Regressor 与 Gradient Boosting Regressor。分类指标选用 Accuracy 和 Macro-F1，"
        "其中 Macro-F1 能更直接反映四个健康阶段的均衡识别能力；回归指标选用 MAE、RMSE 和 R2。"
    )
    add_text(
        doc,
        "跨工况诊断采用源工况训练、目标工况测试的方式评估泛化能力。CORAL 迁移方法通过对齐源域和目标域特征协方差，"
        "降低不同转速和载荷带来的分布偏移。小样本诊断进一步模拟目标工况只给出少量标注样本的工程场景，考察模型"
        "在标注成本受限条件下的适应能力。"
    )


def add_results(doc: Document, summary: dict) -> None:
    classification = load_csv(METRICS_DIR / "classification_metrics.csv")
    rul = load_csv(METRICS_DIR / "rul_metrics.csv")
    cross = load_csv(METRICS_DIR / "cross_condition_metrics.csv")
    few = load_csv(METRICS_DIR / "few_shot_metrics.csv")
    curve = load_csv(METRICS_DIR / "accuracy_curve.csv")

    add_heading(doc, "4 实验结果与分析", 1)
    add_heading(doc, "4.1 波形、频谱与退化趋势分析", 2)
    add_text(
        doc,
        "早期波形整体幅值较小、冲击成分不突出，说明轴承处于较稳定的运行阶段；失效临近阶段的波形幅值和波动范围明显增大，"
        "局部冲击更密集，表明接触表面损伤和动态载荷扰动已经增强。频谱对比进一步说明，退化后能量分布不再集中于低幅值"
        "稳定区间，部分频段幅值上升，高频成分和谱带宽变化为健康阶段识别提供了补充信息。"
    )
    add_picture(doc, "waveform_early.png", "图1 Bearing1_1 早期水平振动波形", width_cm=13.5)
    add_picture(doc, "waveform_late.png", "图2 Bearing1_1 末期水平振动波形", width_cm=13.5)
    add_picture(doc, "spectrum_early.png", "图3 Bearing1_1 早期频谱", width_cm=13.5)
    add_picture(doc, "spectrum_late.png", "图4 Bearing1_1 末期频谱", width_cm=13.5)
    add_text(
        doc,
        "RMS 退化趋势图显示，轴承在寿命前段的振动能量变化较平缓，中后段开始出现持续上升和波动增强。"
        "这说明单一时间点的振动幅值并不足以判断整体健康状态，必须结合寿命序列趋势、统计特征和频域信息共同建模。"
    )
    add_picture(doc, "degradation_trend.png", "图5 Bearing1_1 RMS 退化趋势", width_cm=14.0)

    add_heading(doc, "4.2 健康阶段识别结果", 2)
    rows = [[item["model"], fmt_float(item["accuracy"]), fmt_float(item["macro_f1"])] for item in classification]
    add_table(doc, ["模型", "Accuracy", "Macro-F1"], rows, widths=[5.0, 3.5, 3.5])
    add_text(
        doc,
        "Random Forest 在健康阶段识别中取得最高 Accuracy 和 Macro-F1，说明非线性集成模型更适合处理当前手工特征中的复杂边界。"
        "Gradient Boosting 和 MLP 指标接近，但略低于 Random Forest；SVM 与 Logistic Regression 的表现相对较弱，表明线性或固定核空间"
        "难以充分刻画不同轴承、不同工况和不同退化阶段之间的混合分布。"
    )
    add_picture(doc, "model_comparison.png", "图6 多模型健康阶段识别准确率对比", width_cm=13.5)
    add_picture(doc, "confusion_matrix.png", "图7 最佳分类模型混淆矩阵", width_cm=11.0)
    curve_rows = [[fmt_float(item["training_fraction"], 1), fmt_float(item["accuracy"])] for item in curve]
    add_table(doc, ["训练样本比例", "Accuracy"], curve_rows, widths=[5.0, 5.0])
    add_text(
        doc,
        "准确率曲线从 20% 训练比例的 0.832 上升到全量训练的 0.889，说明增加训练样本能够持续改善模型，但提升幅度逐步变小。"
        "这也提示后续提升的重点不应只放在简单增加样本量上，还需要考虑更稳健的特征选择、工况自适应和退化阶段边界定义。"
    )
    add_picture(doc, "accuracy_curve.png", "图8 训练样本比例与诊断准确率曲线", width_cm=13.0)

    add_heading(doc, "4.3 RUL 预测结果", 2)
    rul_rows = [
        [item["model"], item["target"], fmt_float(item["mae"]), fmt_float(item["rmse"]), fmt_float(item["r2"])]
        for item in rul
    ]
    add_table(doc, ["模型", "预测目标", "MAE", "RMSE", "R2"], rul_rows, widths=[4.6, 3.2, 2.2, 2.2, 2.2])
    add_text(
        doc,
        "RandomForestRegressor 的 MAE 为 0.042、R2 为 0.943，说明归一化 RUL 标签与所提取的统计特征之间存在较强对应关系。"
        "不过 RUL 曲线并非严格线性下降，模型在退化后期更容易受到冲击波动和个体差异影响，因此实际工程应用中应将 RUL 结果"
        "视作趋势估计，而不是单点精确寿命预测。"
    )
    add_picture(doc, "rul_prediction.png", "图9 归一化 RUL 预测曲线", width_cm=14.0)

    add_heading(doc, "4.4 跨工况与迁移诊断分析", 2)
    cross_rows = [
        [
            item["source_condition"],
            item["target_condition"],
            item["method"],
            fmt_float(item["accuracy"]),
            fmt_float(item["macro_f1"]),
        ]
        for item in cross
    ]
    add_table(doc, ["源工况", "目标工况", "方法", "Accuracy", "Macro-F1"], cross_rows, widths=[2.5, 2.5, 3.0, 3.0, 3.0])
    add_text(
        doc,
        "跨工况结果明显低于主评估结果，说明转速和载荷变化会改变特征分布，使模型在训练工况中学到的判别边界难以直接迁移。"
        "CORAL 并非在所有组合中都优于 direct 方法，例如 Condition 1 到 Condition 2 的 CORAL 结果下降，说明简单二阶统计对齐"
        "可能会破坏部分有判别力的特征；但在 Condition 3 到 Condition 1 中，CORAL 将 Accuracy 提升到 0.485，说明当源域和目标域"
        "偏移方向适合协方差对齐时，迁移诊断可以缓解工况差异。"
    )
    add_picture(doc, "cross_condition.png", "图10 跨工况诊断与 CORAL 迁移对比", width_cm=14.0)

    add_heading(doc, "4.5 小样本诊断分析", 2)
    few_rows = [
        [fmt_float(item["shots_per_class"], 0), item["target_condition"], fmt_float(item["accuracy"]), fmt_float(item["macro_f1"])]
        for item in few
    ]
    add_table(doc, ["每类目标域样本数", "目标工况", "Accuracy", "Macro-F1"], few_rows, widths=[4.5, 3.0, 3.0, 3.0])
    add_text(
        doc,
        "当目标工况每类样本从 1 个增加到 10 个时，Accuracy 从 0.362 提升到 0.484，Macro-F1 从 0.313 提升到 0.473。"
        "这说明少量目标域标注对模型校准有明显价值。与主评估相比，小样本结果仍然偏低，核心原因是目标域样本数量有限，"
        "并且健康阶段内部仍存在轴承个体差异。工程上可考虑主动学习、增量学习或更强的领域自适应方法进一步降低标注成本。"
    )
    add_picture(doc, "few_shot.png", "图11 小样本诊断效果曲线", width_cm=13.5)


def add_engineering_and_github(doc: Document) -> None:
    add_heading(doc, "5 工程实现与仓库关联", 1)
    add_heading(doc, "5.1 项目结构", 2)
    add_text(
        doc,
        "项目按数据、源码、脚本、图表、指标、报告和测试进行组织。核心源码位于 src/bearing_femto，实验入口位于 scripts，"
        "交互式展示入口为 app/streamlit_app.py。outputs/metrics 保存模型评价指标，outputs/figures 保存报告中引用的全部图表。"
    )
    add_table(
        doc,
        ["目录/文件", "作用"],
        [
            ["src/bearing_femto/", "数据读取、特征提取、标签构造、建模、绘图与报告辅助函数"],
            ["scripts/run_pipeline.py", "执行完整实验流程并生成指标、图表和模型文件"],
            ["scripts/prepare_data.py", "解压和准备原始 PHM 数据集"],
            ["app/streamlit_app.py", "Streamlit 图形界面展示实验结果"],
            ["outputs/metrics/", "保存分类、RUL、跨工况、小样本等实验指标"],
            ["outputs/figures/", "保存波形、频谱、退化趋势和模型结果图"],
            ["reports/", "保存 Word、PDF 和 LaTeX 报告"],
        ],
        widths=[5.0, 10.0],
    )
    add_heading(doc, "5.2 GitHub 仓库", 2)
    add_text(
        doc,
        f"本项目已按远程仓库地址进行关联，仓库地址为：{GITHUB_URL}。仓库中应优先保存可复现实验所需的源码、配置、"
        "实验指标、图表和报告文件；原始数据集体积较大，建议通过数据来源说明或本地 data/raw 目录保存，不直接纳入 Git 版本库。"
    )
    add_heading(doc, "5.3 GUI 展示", 2)
    add_text(
        doc,
        "GUI 使用 Streamlit 实现，可查看特征表、波形/频谱图、RMS 退化趋势、分类模型指标、RUL 曲线、跨工况结果和小样本实验结果。"
        "该界面使报告中的图表与实验产物能够直接联动，便于复核实验数据来源。运行命令如下："
    )
    code = doc.add_paragraph(style="CodeBlock")
    code.paragraph_format.first_line_indent = Cm(0)
    run = code.add_run("streamlit run app\\streamlit_app.py")
    set_run_font(run, east_asia="Consolas", ascii_font="Consolas", size=Pt(9))


def add_conclusion(doc: Document) -> None:
    add_heading(doc, "6 结论与不足", 1)
    add_text(
        doc,
        "本项目完成了基于 FEMTO-ST 轴承退化数据集的机械故障智能诊断流程。实验表明，时域和频域统计特征能够有效表征轴承退化，"
        "Random Forest 在健康阶段识别中取得较好效果，归一化 RUL 预测也能较稳定地拟合寿命比例变化。与此同时，跨工况结果明显"
        "低于同分布主评估，说明机械诊断模型在实际部署中必须考虑转速、载荷和设备个体差异造成的分布偏移。"
    )
    add_text(
        doc,
        "报告的主要不足包括：健康阶段标签由寿命比例构造，尚未结合真实失效阈值或人工标注；特征以手工统计量为主，"
        "尚未引入端到端深度模型；CORAL 迁移方法较轻量，不能完全处理复杂非线性域偏移。后续可进一步尝试时序模型、"
        "对比学习、域对抗训练和不确定性估计，使诊断结果更接近工程现场需求。"
    )


def add_references(doc: Document) -> None:
    add_heading(doc, "参考文献", 1)
    references = [
        "Nectoux P., Gouriveau R., Medjaher K., et al. PRONOSTIA: An Experimental Platform for Bearings Accelerated Degradation Tests. IEEE PHM, 2012.",
        "FEMTO-ST Institute. IEEE PHM 2012 Data Challenge Dataset and Challenge Details.",
        "Jardine A. K. S., Lin D., Banjevic D. A review on machinery diagnostics and prognostics implementing condition-based maintenance. Mechanical Systems and Signal Processing, 2006.",
        "Randall R. B., Antoni J. Rolling element bearing diagnostics: A tutorial. Mechanical Systems and Signal Processing, 2011.",
        "Lei Y., Li N., Guo L., et al. Machinery health prognostics: A systematic review from data acquisition to RUL prediction. Mechanical Systems and Signal Processing, 2018.",
        "Breiman L. Random forests. Machine Learning, 2001.",
        "Sun B., Feng J., Saenko K. Return of Frustratingly Easy Domain Adaptation. AAAI, 2016.",
        "Pedregosa F., Varoquaux G., Gramfort A., et al. Scikit-learn: Machine Learning in Python. JMLR, 2011.",
    ]
    for index, item in enumerate(references, start=1):
        add_no_indent(doc, f"[{index}] {item}")


def add_code_appendix(doc: Document) -> None:
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    section.left_margin = Cm(2.0)
    section.right_margin = Cm(2.0)

    add_heading(doc, "附录 A 全部项目代码", 1)
    add_text(
        doc,
        "本附录列出项目中全部可执行源码和关键配置文件。原始数据 CSV、训练得到的模型二进制文件、图片和报告产物不属于源码，"
        "未纳入代码附录。"
    )
    inventory_rows = []
    for path in CODE_FILES:
        if path.exists():
            text = path.read_text(encoding="utf-8")
            inventory_rows.append([relative(path), f"{len(text.splitlines())} 行"])
    add_table(doc, ["文件", "行数"], inventory_rows, widths=[11.5, 3.0])

    for path in CODE_FILES:
        if not path.exists():
            continue
        add_heading(doc, f"A.{CODE_FILES.index(path) + 1} {relative(path)}", 2)
        text = path.read_text(encoding="utf-8").replace("\t", "    ")
        paragraph = doc.add_paragraph(style="CodeBlock")
        paragraph.paragraph_format.first_line_indent = Cm(0)
        run = paragraph.add_run(text)
        set_run_font(run, east_asia="Consolas", ascii_font="Consolas", size=Pt(7.5))
        paragraph.add_run().add_break(WD_BREAK.PAGE)


def build_report() -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    summary = load_json(METRICS_DIR / "summary_metrics.json")
    doc = init_document()
    add_cover(doc)
    add_toc(doc)
    add_abstract(doc, summary)
    add_intro(doc)
    add_dataset_and_method(doc, summary)
    add_results(doc, summary)
    add_engineering_and_github(doc)
    add_conclusion(doc)
    add_references(doc)
    add_code_appendix(doc)
    doc.save(OUTPUT_DOCX)
    return OUTPUT_DOCX


if __name__ == "__main__":
    output = build_report()
    print(f"Wrote {output}")
