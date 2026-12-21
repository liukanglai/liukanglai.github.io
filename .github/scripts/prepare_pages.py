"""Apply site-specific compatibility paths to a Hugo publish directory."""

import shutil
import sys
from pathlib import Path


def prepare(site):
    # Tracked public/ files survive Hugo builds even when HTML input is ignored.
    for page in (
        "language/python/python/a-simple-web/templates",
        "language/python/python/pycharmprojects/flaskproject/templates",
        "web/web-projects/liukanglai.github.io",
        "web/web-projects/test-site",
    ):
        (site / "posts/computer" / page / "index.html").unlink(missing_ok=True)

    # New Hugo nests these resources under a page bundle. Keep old links
    # without copying unpublished sources from the project directory.
    bundle = site / "posts/computer/language/python/python"
    for src in (bundle / "posts/Computer/Language/Python/Python").rglob("*"):
        if src.is_file() and src.suffix.lower() != ".html":
            dst = site / src.relative_to(bundle)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)

    for source, page in (
        ("OpenWrt+/2020-07-18_17-12.png", "openwrt+/configure"),
        ("TypeSetting/Markdown/alpha.png", "typesetting/markdown/equation"),
    ):
        image = Path("content/posts/Computer") / source
        dest = site / "posts/computer" / page
        if not (dest / "index.html").is_file():
            raise RuntimeError("Image destination page missing")
        shutil.copyfile(image, dest / image.name)


if __name__ == "__main__":
    prepare(Path(sys.argv[1]))
