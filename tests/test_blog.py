import ast
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class BlogCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "site"
        self.root.mkdir()
        for name in ("blog.py", "blog_hugo.py"):
            shutil.copy(Path(__file__).resolve().parents[1] / name, self.root)
        (self.root / "blog_hugo.py").write_text(
            'def hugo(root):\n    raise RuntimeError("unexpected Hugo call")\n',
            encoding="utf-8",
        )
        self.draft = self.root / ".drafts" / "post-1.md"
        self.posts = self.root / "content" / "posts"

    def cli(self, *args, success=False):
        result = subprocess.run(
            [sys.executable, self.root / "blog.py", *args],
            cwd=self.root.parent, capture_output=True, timeout=10,
        )
        output = result.stdout + result.stderr
        self.assertNotIn(b"unexpected Hugo call", output)
        self.assertEqual(result.returncode == 0, success, output)

    def test_new(self):
        title = '中文：标题: "引号"'
        self.cli("new", "post-1", title, success=True)
        original = self.draft.read_text(encoding="utf-8")
        start, header, _ = original.split("---", 2)
        self.assertEqual(start, "")
        fields = header.splitlines()
        data = dict(line.split(":", 1) for line in fields if ":" in line)
        self.assertEqual(ast.literal_eval(data["title"].strip()), title)
        self.assertEqual(data["draft"].strip(), "true")
        self.assertTrue(data["date"].strip())
        self.assertIn("tags", data)
        self.cli("new", "post-1", "replacement")
        self.assertEqual(self.draft.read_text(encoding="utf-8"), original)

    def test_invalid_new(self):
        for slug in ("index", "../outside", "Upper", "a_b", "中文"):
            with self.subTest(slug=slug):
                self.cli("new", slug, "Title")
        self.cli("new", "post-1", "")
        self.assertFalse(list(self.root.parent.rglob("*.md")))

    def test_existing_post(self):
        self.posts.mkdir(parents=True)
        post = self.posts / self.draft.name
        post.write_text("published", encoding="utf-8")
        self.cli("new", "post-1", "Title")
        self.assertFalse(self.draft.exists())
        self.assertEqual(post.read_text(encoding="utf-8"), "published")

    def test_publish_missing_or_empty(self):
        self.cli("publish", "post-1")
        self.assertFalse((self.root / "content").exists())
        self.cli("new", "post-1", "Title", success=True)
        original = self.draft.read_bytes()
        self.cli("publish", "post-1")
        self.assertFalse((self.root / "content").exists())
        self.assertEqual(self.draft.read_bytes(), original)
