from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


st.set_page_config(page_title="FEMTO-ST 轴承退化诊断", layout="wide")
st.title("FEMTO-ST 轴承退化智能诊断演示")

features_path = PROJECT_ROOT / "data" / "processed" / "features_learning_sample.csv"
metrics_dir = PROJECT_ROOT / "outputs" / "metrics"
figures_dir = PROJECT_ROOT / "outputs" / "figures"

if not features_path.exists():
    st.warning("尚未生成实验结果。请先运行：python scripts/run_pipeline.py --max-files-per-bearing 80")
    st.stop()

features = pd.read_csv(features_path)
classification = pd.read_csv(metrics_dir / "classification_metrics.csv")
rul = pd.read_csv(metrics_dir / "rul_metrics.csv")
cross = pd.read_csv(metrics_dir / "cross_condition_metrics.csv")
few_shot = pd.read_csv(metrics_dir / "few_shot_metrics.csv")

col1, col2, col3, col4 = st.columns(4)
col1.metric("样本数", len(features))
col2.metric("轴承数", features["bearing"].nunique())
col3.metric("特征数", len([c for c in features.columns if c.startswith(("h_", "v_"))]))
col4.metric("最佳分类准确率", f"{classification.iloc[0]['accuracy']:.3f}")

tab_data, tab_figures, tab_metrics = st.tabs(["数据浏览", "图表展示", "模型指标"])

with tab_data:
    bearing = st.selectbox("轴承编号", sorted(features["bearing"].unique()))
    subset = features[features["bearing"] == bearing].sort_values("sample_index")
    st.line_chart(subset.set_index("life_fraction")[["h_rms", "v_rms"]])
    st.dataframe(subset.head(50), use_container_width=True)

with tab_figures:
    figure_names = [
        "waveform_early.png",
        "waveform_late.png",
        "spectrum_early.png",
        "spectrum_late.png",
        "degradation_trend.png",
        "model_comparison.png",
        "confusion_matrix.png",
        "accuracy_curve.png",
        "rul_prediction.png",
        "cross_condition.png",
        "few_shot.png",
    ]
    selected = st.selectbox("选择图表", figure_names)
    st.image(str(figures_dir / selected), use_container_width=True)

with tab_metrics:
    st.subheader("健康阶段分类模型对比")
    st.dataframe(classification, use_container_width=True)
    st.subheader("RUL 预测模型")
    st.dataframe(rul, use_container_width=True)
    st.subheader("跨工况迁移诊断")
    st.dataframe(cross, use_container_width=True)
    st.subheader("小样本诊断")
    st.dataframe(few_shot, use_container_width=True)

