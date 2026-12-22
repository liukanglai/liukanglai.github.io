# liukanglai.github.io

个人博客：[liukanglai.github.io](https://liukanglai.github.io/) · [部署记录](https://github.com/liukanglai/liukanglai.github.io/actions)

## 写一篇新文章

在仓库根目录运行，使用 Python 3.11+ 和 Git。首次克隆需包含主题：`git submodule update --init --recursive`。

```sh
python blog.py new my-notes "我的学习笔记"
```

编辑 `.drafts/my-notes.md`，在第二个 `---` 后写正文。短名只用小写字母、数字和中横线，会成为网址的一部分。保留 `draft: true`，可以填写标签、摘要，或添加 `math: true` 启用公式。

```sh
python blog.py preview my-notes
```

打开终端显示的地址。仅监听 `127.0.0.1`，默认端口 1313，可指定 `--port 8080`。这是一次构建的快照；按 Ctrl+C 停止，修改后重新运行。不带短名时只预览已发布内容。

```sh
python blog.py check my-notes
python blog.py publish my-notes
```

`check` 不带短名时检查整站。`publish` 会重新检查构建、日记排除、RSS、站点地图和搜索索引。仅支持新文章，要求 `main` 工作区干净且与 `origin/main` 同步。核对目标网址后输入短名 `my-notes` 确认，直接回车取消。

确认后只创建并提交 `content/posts/my-notes.md`，自动将发布副本设为 `draft: false`，正常推送到 `main`。推送不代表部署成功，请看上面的部署记录。若推送失败，先用 `git status` 和 `git log -1` 核对本地提交及远端状态，不要重复创建。后续编辑已发布的文章请直接修改 `content/posts/` 内的文件。

`.drafts/` 由 Git 忽略，原稿在发布后仍保留，不会自动备份。不要在公开文章或属性中放入密钥和私人信息。

## 环境

Windows 或 Linux x86-64。首次预览、检查或发布会从 Hugo 官方发行页下载并校验 Hugo Extended 0.172.4，缓存在 `.cache/blog-hugo/`，不修改系统安装。无需安装额外 Python 包。更新线上 Hugo 版本时同步核对 `blog_hugo.py` 的版本和校验值。

运行命令测试：`python -m unittest discover -s tests -v`。
