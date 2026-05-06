from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

REPORTS_DIR = PROJECT_ROOT / "reports"
METRICS_DIR = PROJECT_ROOT / "outputs" / "metrics"

from bearing_femto.reporting import experiment_scope_sentence  # noqa: E402


def latex_escape(value: object) -> str:
    text = str(value)
    replacements = {
        "\\": r"\textbackslash{}",
        "_": r"\_",
        "%": r"\%",
        "&": r"\&",
        "#": r"\#",
    }
    for old, new in replacements.items():
        text = text.replace(old, new)
    return text


def fmt(value: object, digits: int = 3) -> str:
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return latex_escape(value)


def table_rows(frame: pd.DataFrame, columns: list[str], digits: int = 3) -> str:
    lines = []
    for _, row in frame.iterrows():
        cells = [fmt(row[col], digits=digits) for col in columns]
        lines.append(" & ".join(cells) + r" \\")
    return "\n".join(lines)


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with (METRICS_DIR / "summary_metrics.json").open("r", encoding="utf-8") as handle:
        summary = json.load(handle)

    classification = pd.read_csv(METRICS_DIR / "classification_metrics.csv")
    rul = pd.read_csv(METRICS_DIR / "rul_metrics.csv")
    cross = pd.read_csv(METRICS_DIR / "cross_condition_metrics.csv")
    few_shot = pd.read_csv(METRICS_DIR / "few_shot_metrics.csv")

    cls_rows = table_rows(classification, ["model", "accuracy", "macro_f1"])
    rul_rows = table_rows(rul, ["model", "target", "mae", "rmse", "r2"])
    cross_rows = table_rows(cross, ["source_condition", "target_condition", "method", "accuracy", "macro_f1"])
    few_rows = table_rows(few_shot, ["shots_per_class", "target_condition", "accuracy", "macro_f1"])

    best_classifier = summary["best_classifier"]
    best_rul = summary["best_rul_model"]
    best_few = summary["best_few_shot"]
    best_cross = summary["best_cross_condition"]
    scope_sentence = latex_escape(experiment_scope_sentence(summary))
    feature_file = latex_escape(summary.get("feature_file", "data/processed/features_learning.csv"))

    tex = rf"""\documentclass[UTF8,a4paper,12pt]{{ctexart}}
\usepackage{{geometry}}
\usepackage{{graphicx}}
\usepackage{{float}}
\usepackage{{booktabs}}
\usepackage{{longtable}}
\usepackage{{array}}
\usepackage{{hyperref}}
\usepackage{{xurl}}
\usepackage{{enumitem}}
\geometry{{left=2.5cm,right=2.5cm,top=2.5cm,bottom=2.5cm}}
\hypersetup{{colorlinks=true,linkcolor=black,urlcolor=blue}}
\setlist{{nosep,leftmargin=2em}}
\renewcommand{{\arraystretch}}{{1.25}}
\graphicspath{{{{outputs/figures/}}}}

\title{{\textbf{{基于 FEMTO-ST 轴承退化数据集的机械故障智能诊断报告}}}}
\author{{机械故障诊断项目}}
\date{{2026年4月28日}}

\begin{{document}}
\maketitle
\tableofcontents
\newpage

\section{{摘要}}

本文基于法国 FEMTO-ST / PRONOSTIA 轴承退化数据集构建机械故障智能诊断流程。该数据集来源于 IEEE PHM 2012 Data Challenge 和 PRONOSTIA 加速退化试验平台[1,2]。项目将原始振动信号处理为可建模样本，提取时域、频域和时频相关特征，完成健康阶段识别、归一化剩余寿命预测、跨工况迁移诊断和小样本诊断实验，并提供 Streamlit 图形界面用于结果展示。

{scope_sentence}主模型评估采用工况-健康阶段组合分层样本留出：训练集约 70\%，测试集约 30\%，并保证不同工况和健康阶段在训练/测试中均有覆盖。健康阶段识别最佳模型为 {latex_escape(best_classifier["model"])}，测试准确率为 {fmt(best_classifier["accuracy"])}，Macro-F1 为 {fmt(best_classifier["macro_f1"])}。归一化 RUL 预测最佳模型为 {latex_escape(best_rul["model"])}，MAE 为 {fmt(best_rul["mae"])}，RMSE 为 {fmt(best_rul["rmse"])}，$R^2$ 为 {fmt(best_rul["r2"])}。

\section{{数据集与任务定义}}

\subsection{{数据集说明}}

FEMTO-ST / PRONOSTIA 数据集来自 IEEE PHM 2012 Data Challenge，包含不同转速和载荷下的轴承全寿命退化数据[1,2]。常用工况包括：

\begin{{longtable}}{{p{{0.18\textwidth}}p{{0.22\textwidth}}p{{0.22\textwidth}}p{{0.28\textwidth}}}}
\toprule
\textbf{{工况}} & \textbf{{转速}} & \textbf{{径向载荷}} & \textbf{{轴承编号}} \\
\midrule
Condition 1 & 1800 rpm & 4000 N & Bearing1\_1 至 Bearing1\_7 \\
Condition 2 & 1650 rpm & 4200 N & Bearing2\_1 至 Bearing2\_7 \\
Condition 3 & 1500 rpm & 5000 N & Bearing3\_1 至 Bearing3\_3 \\
\bottomrule
\end{{longtable}}

原始 CSV 文件无表头，每行包含时间字段和水平、垂直两个方向的加速度信号。单个 CSV 片段通常对应 0.1 s 振动采样，采样频率约为 25.6 kHz[2]。

\subsection{{任务定义}}

该数据集是自然退化到失效的 run-to-failure 数据，不是固定故障部位分类数据。面向状态维修的机械诊断与预测通常包括数据采集、状态表征、健康阶段划分和剩余寿命预测等环节[3,5]，因此本文将机械故障诊断任务定义为：

\begin{{enumerate}}
  \item 健康阶段识别：将轴承退化过程划分为正常、早期退化、中期退化、失效临近四类状态；
  \item RUL 预测：预测归一化剩余寿命比例；
  \item 跨工况诊断：在不同转速和载荷条件之间进行训练与测试；
  \item 迁移诊断：使用 CORAL 特征对齐降低源工况与目标工况分布差异；
  \item 小样本诊断：目标工况仅给定少量标注样本时进行模型适配。
\end{{enumerate}}

\section{{方法}}

\subsection{{预处理与特征提取}}

对每个轴承目录下的 \texttt{{acc\_*.csv}} 文件按时间顺序读取，分别提取水平和垂直方向振动信号。滚动轴承振动诊断通常依赖时域冲击特征、频域能量分布和谱峰信息[4]。本项目预处理包括数值解析、异常值剔除、按文件片段组织样本和特征归一化。每个方向提取以下特征：

\begin{{itemize}}
  \item 时域特征：均值、标准差、RMS、峰值、偏度、峭度、峰值因子、脉冲因子、波形因子；
  \item 频域特征：谱质心、谱带宽、主频、低频能量占比、中频能量占比、高频能量占比；
  \item 融合特征：水平/垂直 RMS 比值、工况转速和载荷。
\end{{itemize}}

\subsection{{标签构造}}

健康阶段标签由寿命比例构造，默认划分为 4 类。RUL 标签采用归一化剩余寿命比例：

\begin{{center}}
\texttt{{RUL\_norm = 1 - (i - 1) / (N - 1)}}
\end{{center}}

其中 $i$ 为当前样本序号，$N$ 为该轴承全寿命样本总数。采用归一化 RUL 可以降低不同轴承寿命长度差异对模型评价的影响，这与机械健康预测中常见的健康指标构造、健康阶段划分和 RUL 建模思路一致[5]。

\subsection{{模型与评价}}

健康阶段识别使用 Logistic Regression、SVM、Random Forest、Gradient Boosting 和 MLP 进行对比，其中 SVM、随机森林和梯度提升分别对应经典统计学习、集成学习和加性提升树模型[6-8]。RUL 预测使用 Random Forest Regressor 和 Gradient Boosting Regressor。项目实现基于 scikit-learn 机器学习工具链[9]。跨工况诊断使用源工况训练、目标工况测试的方式评价泛化能力；迁移诊断在此基础上加入 CORAL 特征对齐[10]；小样本诊断在源工况训练集基础上加入目标工况每类 $k$ 个标注样本。MLP 作为轻量神经网络基线，用于呼应深度学习在机械健康监测中的应用趋势[11]。

分类评价指标包括 Accuracy 和 Macro-F1；RUL 预测评价指标包括 MAE、RMSE 和 $R^2$。

\section{{实验结果}}

\subsection{{波形与频谱分析}}

图1 展示 Bearing1\_1 早期和末期水平振动波形。末期信号冲击成分更明显，幅值波动加剧，符合轴承退化时振动响应增强的常见特征[4]。

\begin{{figure}}
\centering
\includegraphics[width=0.48\textwidth]{{waveform_early.png}}
\includegraphics[width=0.48\textwidth]{{waveform_late.png}}
\caption{{Bearing1\_1 早期与末期水平振动波形}}
\end{{figure}}

图2 展示对应频谱。退化后频域能量分布发生变化，部分频段幅值增大，说明频域特征可以辅助识别退化状态。

\begin{{figure}}
\centering
\includegraphics[width=0.48\textwidth]{{spectrum_early.png}}
\includegraphics[width=0.48\textwidth]{{spectrum_late.png}}
\caption{{Bearing1\_1 早期与末期频谱}}
\end{{figure}}

图3 为 Bearing1\_1 水平 RMS 随寿命比例变化的趋势图。RMS 指标在退化后期呈现上升和波动增强趋势。

\begin{{figure}}
\centering
\includegraphics[width=0.82\textwidth]{{degradation_trend.png}}
\caption{{Bearing1\_1 RMS 退化趋势}}
\end{{figure}}

\subsection{{健康阶段识别}}

表1 给出了多模型健康阶段识别结果。主评估采用工况-健康阶段组合分层样本留出，避免随机轴承分组切分导致训练集中缺少某一工况的问题；跨工况和迁移能力仍在后续独立实验中评估。

\begin{{longtable}}{{p{{0.35\textwidth}}p{{0.22\textwidth}}p{{0.22\textwidth}}}}
\caption{{健康阶段识别模型对比}}\\
\toprule
\textbf{{模型}} & \textbf{{Accuracy}} & \textbf{{Macro-F1}} \\
\midrule
{cls_rows}
\bottomrule
\end{{longtable}}

图4 为模型准确率对比，图5 为最佳模型混淆矩阵。

\begin{{figure}}
\centering
\includegraphics[width=0.78\textwidth]{{model_comparison.png}}
\caption{{多模型健康阶段识别准确率对比}}
\end{{figure}}

\begin{{figure}}
\centering
\includegraphics[width=0.62\textwidth]{{confusion_matrix.png}}
\caption{{最佳分类模型混淆矩阵}}
\end{{figure}}

图6 给出了训练样本比例与测试准确率的关系。该曲线用于观察样本量增加对模型稳定性的影响。

\begin{{figure}}
\centering
\includegraphics[width=0.72\textwidth]{{accuracy_curve.png}}
\caption{{训练样本比例与诊断准确率曲线}}
\end{{figure}}

\subsection{{RUL 预测}}

表2 给出了归一化 RUL 预测结果。最佳模型为 {latex_escape(best_rul["model"])}，$R^2$ 为 {fmt(best_rul["r2"])}。结果说明，在工况和健康阶段均衡覆盖的主评估设置下，轻量手工特征已经能较好拟合退化趋势；RUL 预测仍需结合健康指标、退化阶段和失效阈值综合分析[5]。

\begin{{longtable}}{{p{{0.30\textwidth}}p{{0.18\textwidth}}p{{0.15\textwidth}}p{{0.15\textwidth}}p{{0.12\textwidth}}}}
\caption{{RUL 预测模型对比}}\\
\toprule
\textbf{{模型}} & \textbf{{目标}} & \textbf{{MAE}} & \textbf{{RMSE}} & \textbf{{$R^2$}} \\
\midrule
{rul_rows}
\bottomrule
\end{{longtable}}

\begin{{figure}}
\centering
\includegraphics[width=0.82\textwidth]{{rul_prediction.png}}
\caption{{归一化 RUL 预测曲线}}
\end{{figure}}

\subsection{{跨工况与迁移诊断}}

表3 展示跨工况诊断和 CORAL 迁移诊断结果。CORAL 通过对齐源域和目标域的二阶统计量来降低域偏移[10]。最佳跨工况组合为 Condition {fmt(best_cross.get("source_condition", "-"), 0)} 到 Condition {fmt(best_cross.get("target_condition", "-"), 0)}，方法为 {latex_escape(best_cross.get("method", "-"))}，Accuracy 为 {fmt(best_cross.get("accuracy", 0.0))}。

\begin{{longtable}}{{p{{0.18\textwidth}}p{{0.18\textwidth}}p{{0.20\textwidth}}p{{0.18\textwidth}}p{{0.18\textwidth}}}}
\caption{{跨工况与迁移诊断结果}}\\
\toprule
\textbf{{源工况}} & \textbf{{目标工况}} & \textbf{{方法}} & \textbf{{Accuracy}} & \textbf{{Macro-F1}} \\
\midrule
{cross_rows}
\bottomrule
\end{{longtable}}

\begin{{figure}}
\centering
\includegraphics[width=0.82\textwidth]{{cross_condition.png}}
\caption{{跨工况诊断与 CORAL 迁移对比}}
\end{{figure}}

\subsection{{小样本诊断}}

表4 展示目标工况少量标注样本下的诊断结果。实验中，当目标工况每类提供 {fmt(best_few.get("shots_per_class", 0), 0)} 个标注样本时，Accuracy 达到 {fmt(best_few.get("accuracy", 0.0))}，Macro-F1 达到 {fmt(best_few.get("macro_f1", 0.0))}。这说明少量目标工况标注样本能够明显改善跨域诊断效果。

\begin{{longtable}}{{p{{0.22\textwidth}}p{{0.22\textwidth}}p{{0.22\textwidth}}p{{0.22\textwidth}}}}
\caption{{小样本诊断结果}}\\
\toprule
\textbf{{每类样本数}} & \textbf{{目标工况}} & \textbf{{Accuracy}} & \textbf{{Macro-F1}} \\
\midrule
{few_rows}
\bottomrule
\end{{longtable}}

\begin{{figure}}
\centering
\includegraphics[width=0.78\textwidth]{{few_shot.png}}
\caption{{小样本诊断效果曲线}}
\end{{figure}}

\section{{GUI 展示}}

项目提供 Streamlit GUI，入口文件为 \texttt{{app/streamlit\_app.py}}。界面支持选择轴承编号、查看 RMS 退化趋势、浏览原始图表、查看多模型指标、跨工况迁移诊断结果和小样本诊断结果。运行命令如下：

\begin{{verbatim}}
streamlit run app\streamlit_app.py
\end{{verbatim}}

\section{{结论}}

本文完成了 FEMTO-ST 轴承退化数据集上的完整智能诊断流程，覆盖数据读取、信号预处理、特征提取、健康阶段识别、RUL 预测、跨工况迁移诊断、小样本诊断、GUI 展示和报告生成。整体流程与机械状态维修和健康预测的典型技术链条一致[3,5]。实验结果表明：

\begin{{enumerate}}
  \item 时域和频域特征能够反映轴承退化过程，RMS、频谱能量等指标在退化后期变化明显；
  \item 跨轴承健康阶段识别难度较高，轴承个体差异会导致泛化性能下降；
  \item 归一化 RUL 比绝对 RUL 更适合不同寿命长度轴承之间的统一建模；
  \item 跨工况诊断存在明显分布差异，迁移诊断和少量目标样本适配是必要扩展；
  \item 小样本目标工况微调可以提升诊断指标，符合实际工程中标注数据稀缺的应用场景。
\end{{enumerate}}

\section{{交付文件说明}}

本项目主要交付如下：

\begin{{itemize}}
  \item 源码：\texttt{{src/bearing\_femto/}}；
  \item 实验脚本：\texttt{{scripts/run\_pipeline.py}}；
  \item 数据准备脚本：\texttt{{scripts/prepare\_data.py}}；
  \item GUI：\texttt{{app/streamlit\_app.py}}；
  \item 特征表：\texttt{{{feature_file}}}；
  \item 指标文件：\texttt{{outputs/metrics/}}；
  \item 图表文件：\texttt{{outputs/figures/}}；
  \item 模型文件：\texttt{{outputs/models/best\_classifier.joblib}}；
  \item 报告源文件和导出文件：\texttt{{reports/}}。
\end{{itemize}}

\section{{优质参考文献支撑关系表}}

\begin{{longtable}}{{p{{0.10\textwidth}}p{{0.22\textwidth}}p{{0.26\textwidth}}p{{0.32\textwidth}}}}
\caption{{参考文献与报告内容对应关系}}\\
\toprule
\textbf{{序号}} & \textbf{{文献类型}} & \textbf{{支撑内容}} & \textbf{{报告引用位置}} \\
\midrule
1--2 & 数据集与试验平台 & PRONOSTIA 平台、PHM 2012 数据挑战、三种工况、run-to-failure 数据组织 & 摘要、数据集说明、任务定义 \\
3--5 & 综述与领域基础 & 状态维修、振动诊断、健康指标、健康阶段划分、RUL 预测 & 任务定义、特征提取、标签构造、RUL 分析、结论 \\
6--9 & 机器学习方法 & SVM、Random Forest、Gradient Boosting、scikit-learn 实现依据 & 模型与评价、健康阶段识别、RUL 预测 \\
10 & 迁移学习方法 & CORAL 跨域特征对齐，支撑跨工况迁移诊断 & 模型与评价、跨工况与迁移诊断 \\
11 & 深度学习扩展 & 机械健康监测中的深度学习方法综述，支撑 MLP/后续深度模型扩展 & 模型与评价、方法扩展说明 \\
\bottomrule
\end{{longtable}}

\section{{参考文献}}

\begin{{enumerate}}

\item
Nectoux, P., Gouriveau, R., Medjaher, K., Ramasso, E., Chebel-Morello, B., Zerhouni, N., and Varnier, C. PRONOSTIA: An Experimental Platform for Bearings Accelerated Degradation Tests. \textit{{IEEE International Conference on Prognostics and Health Management}}, Denver, CO, USA, 2012, pp. 1--8.

\item
FEMTO-ST Institute. IEEE PHM 2012 Data Challenge Dataset and Challenge Details. \url{{https://github.com/wkzs111/phm-ieee-2012-data-challenge-dataset}}.

\item
Jardine, A. K. S., Lin, D., and Banjevic, D. A review on machinery diagnostics and prognostics implementing condition-based maintenance. \textit{{Mechanical Systems and Signal Processing}}, 2006, 20(7): 1483--1510. DOI: \url{{https://doi.org/10.1016/j.ymssp.2005.09.012}}.

\item
Randall, R. B., and Antoni, J. Rolling element bearing diagnostics: A tutorial. \textit{{Mechanical Systems and Signal Processing}}, 2011, 25(2): 485--520. DOI: \url{{https://doi.org/10.1016/j.ymssp.2010.07.017}}.

\item
Lei, Y., Li, N., Guo, L., Li, N., Yan, T., and Lin, J. Machinery health prognostics: A systematic review from data acquisition to RUL prediction. \textit{{Mechanical Systems and Signal Processing}}, 2018, 104: 799--834. DOI: \url{{https://doi.org/10.1016/j.ymssp.2017.11.016}}.

\item
Cortes, C., and Vapnik, V. Support-vector networks. \textit{{Machine Learning}}, 1995, 20: 273--297. DOI: \url{{https://doi.org/10.1007/BF00994018}}.

\item
Breiman, L. Random forests. \textit{{Machine Learning}}, 2001, 45: 5--32. DOI: \url{{https://doi.org/10.1023/A:1010933404324}}.

\item
Friedman, J. H. Greedy function approximation: A gradient boosting machine. \textit{{The Annals of Statistics}}, 2001, 29(5): 1189--1232. DOI: \url{{https://doi.org/10.1214/aos/1013203451}}.

\item
Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., et al. Scikit-learn: Machine Learning in Python. \textit{{Journal of Machine Learning Research}}, 2011, 12(85): 2825--2830.

\item
Sun, B., Feng, J., and Saenko, K. Return of Frustratingly Easy Domain Adaptation. \textit{{AAAI Conference on Artificial Intelligence}}, 2016, 30(1): 2058--2065. DOI: \url{{https://doi.org/10.1609/AAAI.V30I1.10306}}.

\item
Zhao, R., Yan, R., Chen, Z., Mao, K., Wang, P., and Gao, R. X. Deep learning and its applications to machine health monitoring. \textit{{Mechanical Systems and Signal Processing}}, 2019, 115: 213--237. DOI: \url{{https://doi.org/10.1016/j.ymssp.2018.05.050}}.

\end{{enumerate}}

\end{{document}}
"""

    output = REPORTS_DIR / "femto_st_report.tex"
    output.write_text(tex, encoding="utf-8")
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
