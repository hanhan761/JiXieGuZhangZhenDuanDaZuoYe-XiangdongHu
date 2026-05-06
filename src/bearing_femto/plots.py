from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def setup_matplotlib() -> None:
    plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "Arial Unicode MS", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False


def save_waveform(signal: np.ndarray, output: str | Path, title: str, sampling_rate: int = 25600) -> None:
    setup_matplotlib()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    time = np.arange(len(signal)) / sampling_rate
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=150)
    ax.plot(time, signal, linewidth=0.8)
    ax.set_title(title)
    ax.set_xlabel("时间 / s")
    ax.set_ylabel("加速度 / g")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)


def save_spectrum(signal: np.ndarray, output: str | Path, title: str, sampling_rate: int = 25600) -> None:
    setup_matplotlib()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    freqs = np.fft.rfftfreq(len(signal), d=1.0 / sampling_rate)
    spectrum = np.abs(np.fft.rfft(signal))
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=150)
    ax.plot(freqs, spectrum, linewidth=0.8)
    ax.set_xlim(0, sampling_rate / 2)
    ax.set_title(title)
    ax.set_xlabel("频率 / Hz")
    ax.set_ylabel("幅值")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)


def save_metric_line(frame: pd.DataFrame, x: str, y: str, output: str | Path, title: str, xlabel: str, ylabel: str) -> None:
    setup_matplotlib()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.2, 4), dpi=150)
    ax.plot(frame[x], frame[y], marker="o", linewidth=1.8)
    ax.set_title(title)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)


def save_model_bar(metrics: pd.DataFrame, output: str | Path) -> None:
    setup_matplotlib()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    plot_data = metrics.sort_values("accuracy", ascending=True)
    ax.barh(plot_data["model"], plot_data["accuracy"], color="#4472C4")
    ax.set_xlim(0, 1)
    ax.set_xlabel("Accuracy")
    ax.set_title("多模型健康阶段识别准确率对比")
    ax.grid(axis="x", alpha=0.25)
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)


def save_confusion_matrix(matrix: np.ndarray, labels: list[str], output: str | Path, title: str) -> None:
    setup_matplotlib()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(5.2, 4.6), dpi=150)
    image = ax.imshow(matrix, cmap="Blues")
    ax.set_xticks(np.arange(len(labels)), labels=labels, rotation=30, ha="right")
    ax.set_yticks(np.arange(len(labels)), labels=labels)
    ax.set_xlabel("预测标签")
    ax.set_ylabel("真实标签")
    ax.set_title(title)
    for row in range(matrix.shape[0]):
        for col in range(matrix.shape[1]):
            ax.text(col, row, int(matrix[row, col]), ha="center", va="center", color="black")
    fig.colorbar(image, ax=ax, shrink=0.8)
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)


def save_rul_prediction(y_true: np.ndarray, y_pred: np.ndarray, output: str | Path) -> None:
    setup_matplotlib()
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    order = np.argsort(y_true)[::-1]
    fig, ax = plt.subplots(figsize=(8, 4), dpi=150)
    ax.plot(np.asarray(y_true)[order], label="真实 RUL", linewidth=1.8)
    ax.plot(np.asarray(y_pred)[order], label="预测 RUL", linewidth=1.8)
    ax.set_title("归一化剩余寿命预测曲线")
    ax.set_xlabel("测试样本序号（按真实 RUL 排序）")
    ax.set_ylabel("归一化 RUL")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(output)
    plt.close(fig)
