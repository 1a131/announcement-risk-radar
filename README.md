# 公告风险雷达：替代云端部署包

此目录已经生成网站源代码、893 条初始公告、1—10 分评分规则，以及 GitHub Actions 每日采集和 GitHub Pages 发布工作流。当前未上传、未连接 GitHub、未发布新地址。不会使用用户电脑执行每日采集。

## 运行方式

安装 Python 3.13 和 `requirements.txt` 后，`python scripts/update.py` 回查最近三天并补采缺口，成功后原子合并历史。查询失败则退出并保留此前已发布的数据。`python scripts/build_static.py` 生成 public/，所有资源使用相对地址，适配仓库子路径。

工作流每日 UTC 15:30（北京时间 23:30）运行，支持手动触发。完整采集成功后将历史快照提交到仓库，再部署网站；任务报错时保留上一网站版本，错误在 Actions 中查看。云端调度可能延迟，不承诺精确到秒。公开仓库长期无活动可能被平台暂停定时任务，应在运维中检查。

## 正式部署前仍需完成

1. 连接实际 GitHub 账号，并确认仓库及网站的访问范围。当前 Sites 网站仅本人可见；没有自动将其改为公开。
2. 将本目录作为独立仓库上传，在仓库 Settings / Pages 中选择 GitHub Actions。
3. 手动运行一次 Daily announcement radar；检查公告采集、历史提交和 Pages 部署均成功，实际打开部署地址。
4. 检查下一次日程及网站的数据更新时间。

GitHub Pages 通常对外公开，即使源仓库私有；不能把私有仓库等同于私有网站。GitHub Free 的 Pages 面向公开仓库。若需仅本人访问，应改用具备身份认证的托管方案，并确认账号套餐和实际访问能力。

官方说明：
- https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages
- https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site

当前实现为规则评分及原文摘录式摘要，不依赖模型密钥。评分解释与研究局限见《评分体系与研究方法.md》。采集入口仍是巨潮资讯，标题关键词可能漏报。
