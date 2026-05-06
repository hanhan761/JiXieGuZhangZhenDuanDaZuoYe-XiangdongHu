# Findings

## Dataset
- 压缩包路径：`../phm-ieee-2012-data-challenge-dataset-master.zip`。
- 压缩包包含 42742 个 CSV 文件，目录包括 `Learning_set`、`Test_set`、`Full_Test_Set`。
- CSV 样例无表头，每行 6 列，最后两列为水平/垂直方向振动加速度；前四列为时间相关字段。
- Learning_set 包含 6 个完整退化训练轴承：Bearing1_1、Bearing1_2、Bearing2_1、Bearing2_2、Bearing3_1、Bearing3_2。
- Full_Test_Set 包含 11 个完整测试轴承，可用于离线评估。

## Task Definition
- FEMTO-ST 是退化寿命数据，不是固定故障部位分类数据。
- 本项目采用健康阶段识别 + RUL 预测。
- 跨工况诊断使用 Bearing 编号前缀映射工况：1=1800 rpm/4000 N，2=1650 rpm/4200 N，3=1500 rpm/5000 N。

## Implementation Notes
- 默认抽样运行，保留参数支持扩大样本数。
- 2026-04-28：Learning_set 六个训练轴承的 `acc_*.csv` 数量分别为 Bearing1_1=2803、Bearing1_2=871、Bearing2_1=911、Bearing2_2=797、Bearing3_1=515、Bearing3_2=1637，合计 7534。
- 现有 `reports/femto_st_report.tex` 固定写“快速复现实验”和“每个轴承 80 个 CSV”，全量运行后必须改为根据实际 summary 自动描述，否则报告与实验不一致。
- 全量管线命令：`python scripts\run_pipeline.py --max-files-per-bearing 0`。输出 summary 显示 `run_mode=full`、`n_samples=7534`、`n_features=33`、最佳分类器为 SVM（Accuracy=0.40896253059687443，Macro-F1=0.2985535736152529），最佳 RUL 模型为 GradientBoostingRegressor（MAE=0.20202016421359287，RMSE=0.2701900163648892，R2=0.12495752085507061）。

## 2026-04-28 Reference Research

- PRONOSTIA/FEMTO-ST 原始论文：Nectoux et al., “PRONOSTIA: An Experimental Platform for Bearings Accelerated Degradation Tests,” IEEE PHM 2012, pp. 1-8。可支撑数据集来源、三工况、run-to-failure 和 RUL 任务定义。
- IEEE PHM 2012 challenge PDF / GitHub README：训练集 6 个 run-to-failure 轴承、测试集 11 个轴承，三种工况为 1800 rpm/4000 N、1650 rpm/4200 N、1500 rpm/5000 N。
- 轴承振动诊断综述：Randall & Antoni, “Rolling Element Bearing Diagnostics - A Tutorial,” MSSP 25(2), 485-520, 2011, DOI 10.1016/j.ymssp.2010.07.017。可支撑波形、频谱、振动特征分析。
- CBM/诊断/预测综述：Jardine, Lin & Banjevic, MSSP 20(7), 1483-1510, 2006, DOI 10.1016/j.ymssp.2005.09.012。可支撑状态监测、数据处理、维护决策总体背景。
- 机械健康预测系统综述：Lei et al., “Machinery health prognostics: A systematic review from data acquisition to RUL prediction,” MSSP 104, 799-834, 2018, DOI 10.1016/j.ymssp.2017.11.016。可支撑 HI 构造、健康阶段划分、RUL 预测流程。
- CORAL 迁移学习：Sun, Feng & Saenko, “Return of Frustratingly Easy Domain Adaptation,” AAAI 2016, pp. 2058-2065, DOI 10.1609/AAAI.V30I1.10306。可支撑跨工况 CORAL 特征对齐。
- 机器学习模型引用：Cortes & Vapnik 1995（SVM，DOI 10.1007/BF00994018）、Breiman 2001（Random Forests，DOI 10.1023/A:1010933404324）、Friedman 2001（Gradient Boosting，DOI 10.1214/aos/1013203451）、Pedregosa et al. 2011（scikit-learn，JMLR 12:2825-2830）。
- 深度学习健康监测综述：Zhao et al., “Deep learning and its applications to machine health monitoring,” MSSP 115, 213-237, 2019, DOI 10.1016/j.ymssp.2018.05.050。可作为 MLP/深度模型扩展背景引用。

## 2026-04-28 Final Audit Findings

- The earlier full-run SVM Accuracy=0.40896253059687443 and RUL R2=0.12495752085507061 entries are superseded by the corrected primary evaluation split.
- Root cause of the weak main metrics was the previous random group split: with only six bearings and imbalanced bearing lengths, the train/test split could omit a whole condition from training. The primary classification/RUL evaluation now uses condition-stage stratified sample holdout.
- Current full-run summary: `run_mode=full`, `n_samples=7534`, `n_features=33`, train samples=5273, test samples=2261.
- Current best classifier: RandomForest, Accuracy=0.8894294559929234, Macro-F1=0.8898262500976749.
- Current best RUL model: RandomForestRegressor, MAE=0.04170810401506466, RMSE=0.06931509144303748, R2=0.9429849695955729.
- Cross-condition and CORAL transfer experiments remain separate stricter generalization checks; best recorded cross-condition result is Condition 3 to Condition 1 with CORAL, Accuracy=0.4853021230266739.
- Optional deep-model note: no PyTorch 1D-CNN/CNN-LSTM implementation is included in the final runnable project. The neural-network comparison is represented by scikit-learn MLP, which avoids heavy dependency installation while preserving a neural baseline for the course report.
