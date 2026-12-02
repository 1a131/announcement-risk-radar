# 公告风险雷达

公开网站：https://1a131.github.io/announcement-risk-radar/

2026 年 11 月起的 A 股公告风险追踪，1—10 分可解释评分。网站由 GitHub Pages 托管，GitHub Actions 每日北京时间 23:30 在云端采集和发布，无需用户电脑开机。代码、公告快照及评分方法均已公开。

2026-11-30 首次云端日更已成功完成：公告 893 条，涉及 489 家公司，其中 871 条有评分证据、22 条待核实；成功采集时间为北京时间 22:14。该统计是本次运行的快照，后续以网站和 Actions 记录为准。

首次完整运行：https://github.com/1a131/announcement-risk-radar/actions/runs/46436288594

匿名访问及公告源验证：https://github.com/1a131/announcement-risk-radar/actions/runs/46436834290

## 运行方式

安装 Python 3.13 和 `requirements.txt` 后，`python scripts/update.py` 回查最近三天并补采缺口，成功后原子合并历史。查询失败则退出并保留此前已发布的数据。`python scripts/build_static.py` 生成 public/，所有资源使用相对地址，适配仓库子路径。

工作流每日 UTC 15:30（北京时间 23:30）运行，支持手动触发。完整采集成功后将历史快照提交到仓库，再部署网站；任务报错时保留上一网站版本，错误在 Actions 中查看。云端调度可能延迟，不承诺精确到秒。公开仓库长期无活动可能被平台暂停定时任务，应在运维中检查。

## 运维与复现

1. 在 Actions 中选择 Daily announcement radar，可手动运行并查看评分测试、采集、历史保存和发布结果。
2. `.github/workflows/daily-radar.yml` 配置每日 UTC 15:30（北京时间 23:30）。任务必须在默认分支保持启用。
3. `data/seed.json` 保存完整历史，`scripts/update.py` 只合并成功查询的新批次；采集失败不会覆盖已发布快照。
4. Verify public website and source 可手动检查网页、脚本、规则、公告 JSON、评分规则说明及巨潮入口；无需访问令牌即可读取公开网页。
5. 本地运行评分与合并测试：`python -m unittest discover -s tests -p '*_test.py'`。依赖为 Python 3.13、pypdf 7.2.0 与 ReportLab 5.1.3。

用户已明确允许网站公开访问。公开页面只有读取能力，不提供写入接口；采集与发布由仓库工作流执行，不在网页中放置账号密钥。

官方说明：
- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site

当前实现为规则评分及原文摘录式摘要，不依赖模型密钥。评分解释与适用边界见 [评分规则说明](docs/scoring.md)。采集入口仍是巨潮资讯，标题关键词可能漏报。

## 评分规则 PDF

网站默认下载 `scoring-rules.pdf`。`scripts/build_pdf.py` 从 `docs/scoring.md` 自动生成 PDF，每次构建同步更新；中文字体随 PDF 嵌入，字体来源和开源许可见 `assets/fonts/`。Markdown 作为维护源文件保留，网站不提供 Word 下载。
