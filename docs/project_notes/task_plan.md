# FEMTO-ST 轴承退化智能诊断项目计划

## Goal
在 `main` 目录内完成一个可运行、可复现、可交付的 FEMTO-ST/PHM 2012 轴承退化智能诊断项目，包含数据组织、核心代码、测试、实验输出、GUI、LaTeX 报告和 Word 报告。

## Scope
- 数据来源：`../phm-ieee-2012-data-challenge-dataset-master.zip`。
- 任务口径：健康阶段识别 + RUL 预测；扩展包含多模型对比、跨工况诊断、迁移/小样本实验和 GUI。
- 默认运行方式：抽样快速跑完整流程，保证普通电脑能复现；代码保留全量运行参数。

## Phases

| Phase | Status | Notes |
|---|---|---|
| 1. 项目结构与数据解压 | complete | 数据已解压到 `data/raw/phm-ieee-2012-data-challenge-dataset-master` |
| 2. TDD 核心模块 | complete | 5 个核心测试通过，覆盖数据读取、发现、特征、标签 |
| 3. 实验管线 | complete | 已生成特征表、分类/RUL/跨工况/小样本指标、11 张图和模型文件 |
| 4. GUI 与运行说明 | complete | 已创建 Streamlit GUI、README、依赖文件和数据准备脚本 |
| 5. 报告生成 | complete | 已生成 LaTeX、PDF、Word，Word 中嵌入 11 张图片 |
| 6. 最终验证 | complete | pytest 6 passed；实验、报告、PDF、Word、GUI HTTP 200 验证完成 |
| 7. 2026-04-28 全量实验与报告完善 | complete | 全量管线、报告 PDF/Word、抽查与测试均已完成 |
| 8. 2026-04-28 参考文献增强 | complete | 已新增 11 条参考文献、正文编号引用、支撑关系表，并重新导出 PDF/Word |

## Decisions
- 健康阶段分类默认 4 类：正常、早期退化、中期退化、失效临近。
- 默认每个轴承抽样读取，避免全量 CSV 带来的长时间运行。
- 传统模型使用 scikit-learn；深度模型提供 PyTorch 1D-CNN 代码，默认快速运行可跳过深度训练。
- GUI 使用 Streamlit。

## Errors Encountered

| Error | Attempt | Resolution |
|---|---|---|
| `ModuleNotFoundError: No module named 'bearing_femto'` | 直接用 `python -c` 从项目根导入包 | 补充标准 `pyproject.toml` 包配置；运行脚本内部也将加入 `src` 路径 |
| `train_test_split(train_size=1.0)` 参数错误 | 实验脚本生成准确率曲线时包含 100% 训练比例 | 增加回归测试；当 fraction >= 1.0 时直接使用全部训练集 |
| XeLaTeX 找不到 `reports\femto_st_report.tex` | TeX 将 Windows 反斜杠路径解释为控制序列 | 改用 `reports/femto_st_report.tex` 正斜杠路径 |
| Pandoc `--resource-path` 被拆成多个命令 | PowerShell 将未加引号的分号视为命令分隔符 | 给 `--resource-path` 参数整体加引号 |
| `Get-ChildItem -LiteralPath reports\机械故障智能诊断报告.*` 找不到路径 | 最终抽查时把通配符传给 `-LiteralPath` | 改用 `Get-ChildItem -Path` 执行通配符匹配 |
 
## 2026-04-28 Completion Audit

- Status: complete.
- Compared planned deliverables against actual files: data preparation, feature extraction, health-stage classification, RUL prediction, multi-model comparison, cross-condition/CORAL transfer experiment, few-shot experiment, figures, GUI, tests, README, LaTeX/PDF/Word report, and reference section are present.
- Final full-run metrics after fixing the primary evaluation split: RandomForest Accuracy=0.8894294559929234, Macro-F1=0.8898262500976749; RandomForestRegressor R2=0.9429849695955729.
- Verification commands passed: `pytest tests -q`; `python scripts\run_pipeline.py --max-files-per-bearing 0`; `python scripts\make_report.py`; `xelatex -interaction=nonstopmode -output-directory reports reports/femto_st_report.tex`; `pandoc reports/femto_st_report.tex --resource-path=".;reports;outputs/figures" -o reports/femto_st_report.docx`; Streamlit HTTP check on local port 8502.
- Scope note: the early optional PyTorch 1D-CNN idea was replaced by a lightweight MLP neural-network baseline to avoid adding a heavy dependency. The planned advanced requirements are still covered by multi-model comparison, cross-condition diagnosis, CORAL transfer, few-shot diagnosis, and GUI.
