"""Create, preview, validate, and explicitly publish one new blog post."""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from blog_hugo import hugo

ROOT = Path(__file__).resolve().parent
POSTS = ROOT / "content/posts"
DRAFTS = ROOT / ".drafts"
SITE = "https://liukanglai.github.io/"


def paths(slug):
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or len(slug) > 80:
        raise ValueError("短名请用小写英文、数字和中横线，如 my-notes。")
    if re.fullmatch(r"index|page|diary|con|prn|aux|nul|com[1-9]|lpt[1-9]", slug):
        raise ValueError("这是保留名称，请换一个短名。")
    for folder in (POSTS, DRAFTS):
        if folder.resolve() != folder:
            raise ValueError("不允许使用指向其他位置的目录。")
    target = POSTS / (slug + ".md")
    if POSTS.exists() and any(p.stem.lower() == slug for p in POSTS.iterdir()):
        raise ValueError("文章或同名目录已存在，不会覆盖。")
    draft = DRAFTS / target.name
    if draft.is_symlink():
        raise ValueError("草稿不能是符号链接。")
    return draft, target


def create(slug, title):
    draft, _ = paths(slug)
    title = title.strip()
    if not title or len(title.splitlines()) != 1:
        raise ValueError("标题必须是非空的一行。")
    DRAFTS.mkdir(exist_ok=True)
    date = datetime.now().astimezone().isoformat(timespec="seconds")
    with draft.open("x", encoding="utf-8", newline="\n") as f:
        f.write(f'---\ntitle: {json.dumps(title, ensure_ascii=False)}\ndate: {date}\n')
        f.write('draft: true\ntags: []\nauthor: liukanglai\ndescription: ""\n---\n\n')
    print(f"已创建本地草稿：{draft}")


def candidate(draft):
    text = draft.read_text(encoding="utf-8-sig")
    match = re.match(r"\A---\n(.*?)\n---(?:\n|$)", text, re.S)
    if not match:
        raise ValueError("需要保留开头的 YAML 属性和分隔线。")
    header = match[1]
    if re.findall(r"^draft:.*$", header, re.M) != ["draft: true"]:
        raise ValueError("保留一行 draft: true，工具会在发布副本中自动更改。")
    if not text[match.end():].strip(" #\t\n"):
        raise ValueError("正文为空，请先写好正文。")
    return text[:match.start(1)] + re.sub(r"^draft: true$", "draft: false", header, flags=re.M) + text[match.end(1):]


def build(tmp, base, post=None, text=None):
    out = tmp / "site"
    args = [str(hugo(ROOT)), "--minify", "--noBuildLock", "--baseURL", base,
            "--destination", str(out), "--cacheDir", str(tmp / "cache")]
    if post:
        content = tmp / "content"
        shutil.copytree(ROOT / "content", content)
        (content / "posts" / post.name).write_text(text, encoding="utf-8", newline="\n")
        args.extend(["--contentDir", str(content)])
    env = dict(os.environ, TEMP=str(tmp), TMP=str(tmp), HUGO_ENVIRONMENT="production", HUGO_ENV="production")
    subprocess.run(args, cwd=ROOT, env=env, check=True)
    subprocess.run([sys.executable, ".github/scripts/prepare_pages.py", out], cwd=ROOT, check=True)
    rss = ET.parse(out / "index.xml").findall("channel/item")
    urls = [item.findtext("link") for item in rss]
    sitemap = ET.parse(out / "sitemap.xml").findall("{*}url/{*}loc")
    search = json.loads((out / "index.json").read_bytes())
    if not (rss and sitemap and search and (out / "index.html").is_file()):
        raise ValueError("站点首页或索引不完整。")
    if (out / "posts/diary").exists() or any(
        "/posts/diary/" in unquote(p.read_text(encoding="utf-8", errors="replace")).lower()
        for p in out.rglob("*") if p.suffix in {".html", ".xml", ".json"}
    ):
        raise ValueError("发现日记残留，已停止。")
    if post:
        path = f"posts/{post.stem}/"
        entry = next((x for x in search if urlsplit(x["permalink"]).path == "/" + path), None)
        if not entry or not entry["title"].strip() or urls.count(base + path) != 1 or not (out / path / "index.html").is_file():
            raise ValueError("新文章未正常生成。请检查标题、日期、路径、草稿和索引设置。")
    print(f"检查通过：RSS {len(rss)}，站点地图 {len(sitemap)}，搜索 {len(search)}。")
    return out


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, encoding="utf-8").strip()


def ensure_synced():
    if git("branch", "--show-current") != "main" or git("status", "--porcelain", "--untracked-files=normal"):
        raise ValueError("请先切到 main 并处理其他未提交的文件。本次不会自动暂存其他改动。")
    remote = git("ls-remote", "--exit-code", "origin", "refs/heads/main").split()[0]
    if remote != git("rev-parse", "HEAD"):
        raise ValueError("本地与远端 main 不一致，请先核对并同步。")


def publish(draft, post, text):
    print(f"将公开：{post.relative_to(ROOT)} → {SITE}posts/{post.stem}/")
    print("请确认正文和属性不含密钥、私人资料，发布后会进入公开 Git 历史。")
    if input(f"输入 {post.stem} 确认推送，其他输入取消：").strip() != post.stem:
        print("已取消，草稿保留。")
        return
    ensure_synced()
    if candidate(draft) != text:
        raise ValueError("检查后草稿有变动，请重新运行。")
    rel = post.relative_to(ROOT).as_posix()
    with post.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text)
    git("add", "--", rel)
    git("-c", "user.name=liukanglai", "-c", "user.email=liukanglai@users.noreply.github.com",
        "commit", "--only", "-m", f"Publish {post.stem}", "--", rel)
    try:
        git("push", "origin", "HEAD:refs/heads/main")
    except subprocess.CalledProcessError:
        print("推送未确认，提交与原草稿均保留。先核对 git status 和远端，不要重复发布。", file=sys.stderr)
        raise
    print(f"已推送 {git('rev-parse', '--short', 'HEAD')}，请查看 GitHub Actions 部署结果。原草稿保留在本地。")


def main():
    parser = argparse.ArgumentParser(description="博客写作工具")
    commands = parser.add_subparsers(dest="action", required=True)
    new = commands.add_parser("new", help="新建本地草稿")
    new.add_argument("slug")
    new.add_argument("title")
    preview = commands.add_parser("preview", help="预览站点或一篇草稿")
    preview.add_argument("slug", nargs="?")
    preview.add_argument("--port", type=int, default=1313)
    commands.add_parser("check", help="检查站点或一篇草稿").add_argument("slug", nargs="?")
    commands.add_parser("publish", help="确认后发布一篇新稿").add_argument("slug")
    args = parser.parse_args()
    if args.action == "new":
        return create(args.slug, args.title)
    draft, post = paths(args.slug) if args.slug else (None, None)
    text = candidate(draft) if draft else None
    if args.action == "publish":
        ensure_synced()
    previewing = args.action == "preview"
    base = f"http://127.0.0.1:{args.port}/" if previewing else SITE
    cache = ROOT / ".cache"
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache, prefix="build-") as folder:
        out = build(Path(folder), base, post, text)
        if previewing:
            handler = partial(SimpleHTTPRequestHandler, directory=str(out))
            with ThreadingHTTPServer(("127.0.0.1", args.port), handler) as server:
                print("本地预览：" + base + (f"posts/{args.slug}/" if post else ""), flush=True)
                server.serve_forever()
        elif args.action == "publish":
            publish(draft, post, text)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("已停止。")
    except (OSError, ValueError, RuntimeError, EOFError, ET.ParseError, subprocess.CalledProcessError) as err:
        sys.exit(f"未完成：{err}")
