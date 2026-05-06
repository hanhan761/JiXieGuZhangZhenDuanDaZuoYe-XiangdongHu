# FEMTO-ST 轴承退化智能诊断项目

GitHub 仓库：<https://github.com/hanhan761/JiXieGuZhangZhenDuanDaZuoYe-XiangdongHu>

本项目基于法国 FEMTO-ST / PRONOSTIA 轴承退化数据集完成机械故障智能诊断实验。任务主线为“健康阶段识别 + 剩余寿命预测（RUL）”，并扩展了多模型对比、跨工况诊断、CORAL 迁移诊断、小样本诊断和 Streamlit GUI 展示。

## 当前结果

全量实验读取 `Learning_set` 中 6 个训练轴承的全部 `acc_*.csv` 文件，共生成 7534 个样本和 33 个数值特征。主评估采用“工况 + 健康阶段”组合分层样本留出，训练集约 70%，测试集约 30%。

| 任务 | 最佳模型 | 关键指标 |
|---|---|---|
| 健康阶段识别 | RandomForest | Accuracy = 0.889，Macro-F1 = 0.890 |
| RUL 预测 | RandomForestRegressor | MAE = 0.0417，RMSE = 0.0693，R2 = 0.943 |
| 跨工况迁移 | Condition 3 -> Condition 1，CORAL | Accuracy = 0.485，Macro-F1 = 0.478 |
| 小样本诊断 | 目标工况每类 10 个样本 | Accuracy = 0.484，Macro-F1 = 0.473 |

跨工况和小样本指标低于主评估是正常现象，它们刻意模拟更严格的工况迁移和目标域标注稀缺场景。

## 目录结构

```text
main/
  app/                  Streamlit GUI
  data/raw/             FEMTO-ST 原始数据
  data/processed/       特征表
  docs/project_notes/   规划、进度和审计记录
  notebooks/            Notebook 使用说明
  outputs/figures/      实验图表
  outputs/metrics/      指标 CSV/JSON
  outputs/models/       保存的最佳分类模型
  reports/              LaTeX、PDF、Word 报告
  scripts/              数据准备、实验和报告生成脚本
  src/bearing_femto/    项目源码
  tests/                自动化测试
```

## 环境安装

建议使用 Python 3.10 及以上版本。当前项目已在 Python 3.13 环境验证。

```powershell
pip install -r requirements.txt
pip install -e .
```

如果不安装本地包，也可以直接运行 `scripts/` 下的脚本；脚本会自动把 `src` 加入 Python 路径。

## 数据准备

原始压缩包默认位于项目上一级目录：

```text
..\phm-ieee-2012-data-challenge-dataset-master.zip
```

当前仓库已经解压到：

```text
data\raw\phm-ieee-2012-data-challenge-dataset-master
```

如需重新解压：

```powershell
python scripts\prepare_data.py
```

## 运行实验

快速复现实验默认每个训练轴承均匀抽样 80 个 CSV 文件：

```powershell
python scripts\run_pipeline.py --max-files-per-bearing 80
```

全量实验读取 6 个训练轴承的全部加速度 CSV：

```powershell
python scripts\run_pipeline.py --max-files-per-bearing 0
```

主要输出：

- `data/processed/features_learning.csv`
- `data/processed/features_learning_sample.csv`
- `outputs/metrics/classification_metrics.csv`
- `outputs/metrics/rul_metrics.csv`
- `outputs/metrics/cross_condition_metrics.csv`
- `outputs/metrics/few_shot_metrics.csv`
- `outputs/metrics/summary_metrics.json`
- `outputs/figures/*.png`
- `outputs/models/best_classifier.joblib`

## 生成报告

报告会读取 `outputs/metrics/` 和 `outputs/figures/` 中的实际结果。

生成规范 Word 报告（含完整代码附录和 GitHub 仓库链接）：

```powershell
python scripts\build_standard_word_report.py
```

生成 LaTeX/PDF 版本：

```powershell
python scripts\make_report.py
xelatex -interaction=nonstopmode -output-directory reports reports/femto_st_report.tex
pandoc reports/femto_st_report.tex --resource-path=".;reports;outputs/figures" -o reports/femto_st_report.docx
```

正式提交文件位于：

- `reports/机械故障智能诊断报告.tex`
- `reports/机械故障智能诊断报告.pdf`
- `reports/机械故障智能诊断报告.docx`

## 运行 GUI

```powershell
streamlit run app\streamlit_app.py
```

GUI 可浏览特征表、波形/频谱/退化趋势图、模型指标、RUL 曲线、跨工况实验和小样本实验结果。

## 运行测试

```powershell
pytest tests
```

测试覆盖数据读取、轴承目录发现、特征提取、标签构造、分层评估切分和准确率曲线边界情况。当前验证结果为 9 个测试通过。

## 实现说明

- 健康阶段标签由寿命比例划分为 4 类：正常、早期退化、中期退化、失效临近。
- RUL 采用归一化剩余寿命比例，降低不同轴承寿命长度差异带来的尺度影响。
- 主评估使用工况-阶段分层样本留出，确保训练集和测试集都覆盖 3 个工况和 4 个健康阶段。
- 跨工况实验单独评估严格泛化能力，并加入 CORAL 特征对齐作为迁移诊断基线。
- 神经网络基线采用 scikit-learn MLP，避免引入 PyTorch 等重依赖。

## 清理规则

项目已保留正式交付物和可复现实验产物。运行过程中产生的缓存、日志和 LaTeX 辅助文件可以安全删除，例如：

- `__pycache__/`
- `.pytest_cache/`
- `*.pyc`
- `*.aux`
- `*.log`
- `*.out`
- `*.toc`
