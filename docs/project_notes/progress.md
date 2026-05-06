# Progress

## 2026-04-25
- 用户要求在 `main` 文件夹内完成完整项目。
- 已创建项目目录结构。
- 已记录数据压缩包结构与 CSV 样例格式。
- 已按 TDD 创建核心测试，首次运行失败于 `ModuleNotFoundError`。
- 已实现 `bearing_femto` 核心包：数据读取、特征提取、标签构造、建模工具、绘图工具。
- 已运行 `pytest tests`，结果 5 passed。
- 已解压原始数据到 `data/raw/phm-ieee-2012-data-challenge-dataset-master`。
- 直接 `python -c` 导入包失败，原因是普通 Python 运行未加载 `src` 路径；已补充 `pyproject.toml` 项目安装配置。
- 第一次运行实验管线失败于 `train_test_split(train_size=1.0)`；已添加失败测试并修复 100% 训练比例分支。
- 已运行 `python scripts\run_pipeline.py --max-files-per-bearing 80`，生成 480 个样本、33 个特征、11 张图、分类/RUL/跨工况/小样本指标和最佳分类器模型。
- 修正汇总 JSON 中小样本最佳结果选择逻辑，并重新运行实验管线。
- 已补充 `README.md`、`requirements.txt`、`scripts/prepare_data.py`、`app/streamlit_app.py` 和 Notebook 说明。
- 已运行语法检查和 `pytest tests`，结果 6 passed。
- 将 RUL 回归目标调整为归一化剩余寿命比例 `rul_percent`，避免不同轴承总寿命长度造成绝对 RUL 指标失真；重新运行管线后 RUL R2 为 0.388。
- 已生成 `reports/femto_st_report.tex`。
- 第一次 XeLaTeX 编译因 Windows 反斜杠路径被 TeX 解释失败；改用正斜杠路径继续。
- PDF 编译成功，输出 `reports/femto_st_report.pdf`。
- 第一次 Pandoc 转 Word 因 PowerShell 分号拆分失败；改用引号保护 `--resource-path`。
- Word 转换成功，输出 `reports/femto_st_report.docx` 和中文命名版本 `reports/机械故障智能诊断报告.docx`；抽查 docx 嵌入 11 张图片。
- 最终验证：`pytest tests` 6 passed；`python scripts\run_pipeline.py --max-files-per-bearing 80` 退出码 0；`python scripts\make_report.py` 退出码 0；XeLaTeX 退出码 0；Pandoc 转 Word 退出码 0。
- 抽查报告 Word：正文约 10101 字符，嵌入 11 张图片，包含波形、频谱、混淆矩阵、准确率曲线、跨工况、小样本等章节。
- 已启动 Streamlit GUI，`http://localhost:8501` 返回 HTTP 200。

## 2026-04-28
- 用户要求在既有 `main` 框架基础上跑全量并完整完善报告。
- 已确认上次默认实验为每轴承抽样 80 个 CSV；本轮 Learning_set 全量共 7534 个 `acc_*.csv`。
- 已发现报告生成脚本存在固定“快速复现实验/每轴承 N 个”描述，全量前需要先补测试并修正 summary/report 文字。
- 已按 TDD 添加全量运行元数据测试，先观察到 2 个测试失败，再实现 `sample_usage_summary` 与 `experiment_scope_sentence`。
- 已更新 `scripts/run_pipeline.py` 输出 `run_mode`、各轴承样本数、实际特征表路径，并更新 `scripts/make_report.py` 使用真实实验范围文字。
- 验证：`pytest tests -q` 通过，结果 8 passed。
- 已执行全量管线：`python scripts\run_pipeline.py --max-files-per-bearing 0`，退出码 0；生成 7534 个样本、33 个特征、11 张图、指标 CSV/JSON 和模型文件。
- 最终抽查中 `Get-ChildItem -LiteralPath reports\机械故障智能诊断报告.*` 因通配符被当作字面路径失败，已记录，改用 `-Path` 重跑。
- 已重新生成报告：`python scripts\make_report.py` 退出码 0；`xelatex -interaction=nonstopmode -output-directory reports reports/femto_st_report.tex` 退出码 0；`pandoc reports/femto_st_report.tex --resource-path=".;reports;outputs/figures" -o reports/femto_st_report.docx` 退出码 0。
- 已同步中文命名交付物：`reports/机械故障智能诊断报告.tex`、`reports/机械故障智能诊断报告.pdf`、`reports/机械故障智能诊断报告.docx`。
- 已抽查 Word 正文，包含“全量实验”“7534”“SVM”“RUL_norm”，未匹配到“快速复现”；docx 内嵌图片数为 11。
- 已更新 `README.md`，补充全量运行命令 `python scripts\run_pipeline.py --max-files-per-bearing 0` 和当前全量样本数。

## 2026-04-28 参考文献增强
- 已启动报告参考文献增强任务，准备把数据集、振动诊断、CBM/RUL、传统模型、CORAL 迁移和深度健康监测相关文献插入报告正文。
- 已通过在线资料查证 PRONOSTIA/PHM 2012、Randall & Antoni 2011、Jardine et al. 2006、Lei et al. 2018、Sun et al. 2016、Pedregosa et al. 2011、Cortes & Vapnik 1995、Breiman 2001、Friedman 2001、Zhao et al. 2019 的关键题录信息。
- 已更新 `scripts/make_report.py`：正文新增 `\cite{...}` 引用，新增“优质参考文献支撑关系表”，参考文献由 2 条扩展为 11 条。
- Word 抽查发现 Pandoc 将 LaTeX `\cite{...}` 导出为空括号；已改为手工编号引用 `[1]`、`[1,2]`，并将参考文献列表改为普通编号列表，保证 Word/PDF 一致。
- Word 抽查进一步发现 LaTeX `\label{...}` 会在 Pandoc 纯文本中留下空 `[]` 占位；已改为手工图表编号并移除报告中的 `\label`。
- 继续排查 Word 空 `[]`，发现与 LaTeX figure 环境的 `[H]` 浮动参数有关；已移除 figure 的 `[H]` 参数以优化 Word 导出。
- 最终生成：`python scripts\make_report.py` 退出码 0；`xelatex -interaction=nonstopmode -output-directory reports reports/femto_st_report.tex` 退出码 0；`pandoc reports/femto_st_report.tex --resource-path=".;reports;outputs/figures" -o reports/femto_st_report.docx` 退出码 0。
- 已同步中文报告文件：`reports/机械故障智能诊断报告.tex`、`reports/机械故障智能诊断报告.pdf`、`reports/机械故障智能诊断报告.docx`。
- 抽查结果：Word 正文包含 `[1,2]`、`[6-8]`、`[10]`、`优质参考文献支撑关系表`、Nectoux/Randall/Zhao 等条目；`word/document.xml` 无字面 `[]`；docx 内嵌图片数仍为 11；LaTeX 日志无 undefined citation/fatal error。

## 2026-04-28 Completion Audit

- Compared `task_plan.md` and root planning notes against the actual project deliverables.
- Re-ran `python -m pytest tests -q`: 9 passed.
- Re-ran `python scripts\run_pipeline.py --max-files-per-bearing 0`: exit code 0, `run_mode=full`, `n_samples=7534`, `n_features=33`.
- Re-ran report generation: `python scripts\make_report.py`, `xelatex -interaction=nonstopmode -output-directory reports reports/femto_st_report.tex`, and `pandoc reports/femto_st_report.tex --resource-path=".;reports;outputs/figures" -o reports/femto_st_report.docx` all exited with code 0.
- Synced Chinese-named report files: `reports/机械故障智能诊断报告.tex`, `reports/机械故障智能诊断报告.pdf`, and `reports/机械故障智能诊断报告.docx`.
- Audited Word content: required sections are present, 11 images are embedded, the stratified evaluation wording is present, current metrics `0.889` and `0.943` are present, old `0.409` metric text is absent, and literal empty `[]` artifacts are absent.
- Verified Streamlit GUI by launching `app\streamlit_app.py` on local port 8502 and receiving HTTP 200.
