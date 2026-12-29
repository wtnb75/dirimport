import os
import tempfile
import types
import unittest

from click.testing import CliRunner

from dirimport import gen
from dirimport._cli import cli


class Test1(unittest.TestCase):
    def gendir(self, tmpd):
        with open(os.path.join(tmpd, "xxx.py"), "w") as tmpfp:
            print('print("hello xxx")', file=tmpfp)
            print("a = True", file=tmpfp)
        with open(os.path.join(tmpd, "yyy.py"), "w") as tmpfp:
            print('print("hello yyy")', file=tmpfp)
            print("b = False", file=tmpfp)
        with open(os.path.join(tmpd, "_zzz.py"), "w") as tmpfp:
            print('print("hello zzz")', file=tmpfp)
            print("c = False", file=tmpfp)
        with open(os.path.join(tmpd, ".aaaa.py"), "w") as tmpfp:
            print('print("hello aaa")', file=tmpfp)

    def test_dig(self):
        with tempfile.TemporaryDirectory(dir=".") as tmpd:
            self.gendir(tmpd)
            resd, resf = gen.dig(tmpd)
            self.assertEqual(["xxx", "yyy"], resf, "files")
            self.assertEqual(0, len(resd), "dirs")

            os.mkdir(os.path.join(tmpd, "hello"))
            os.mkdir(os.path.join(tmpd, "world"))
            resd, resf = gen.dig(tmpd)
            self.assertEqual(["xxx", "yyy"], resf, "files")
            self.assertEqual(0, len(resd), "dirs")

            with open(os.path.join(tmpd, "hello", "xyz.py"), "w") as tmpfp:
                print('print("hello xyz")', file=tmpfp)
            resd, resf = gen.dig(tmpd)
            self.assertEqual(["xxx", "yyy"], resf, "files")
            self.assertEqual(1, len(resd), "dirs")

    def test_gen(self):
        with tempfile.TemporaryDirectory(dir=".") as tmpd:
            self.gendir(tmpd)
            gen.generate(gen.dig(tmpd), tmpd)
            with open(os.path.join(tmpd, "__init__.py")) as tmpfp:
                s = tmpfp.read()
                self.assertIn("from .xxx import *", s, "xxx")
                self.assertIn("from .yyy import *", s, "yyy")
                self.assertNotIn("._zzz", s, "zzz")

            os.mkdir(os.path.join(tmpd, "hello"))
            os.mkdir(os.path.join(tmpd, "world"))
            with open(os.path.join(tmpd, "hello", "xyz.py"), "w") as tmpfp:
                print('print("hello xyz")', file=tmpfp)
            gen.generate(gen.dig(tmpd), tmpd, "initinit.py")
            with open(os.path.join(tmpd, "initinit.py")) as tmpfp:
                s = tmpfp.read()
                self.assertIn("from .xxx import *", s, "xxx")
                self.assertIn("from .yyy import *", s, "yyy")
                self.assertNotIn("._zzz", s, "zzz")
                self.assertIn("from . import hello", s, "hello")
                self.assertNotIn("world", s, "world")
                self.assertIn("noqa", s, "noqa")
            with open(os.path.join(tmpd, "hello", "initinit.py")) as tmpfp:
                s = tmpfp.read()
                self.assertIn("xyz", s, "xyz")

    def test_skip_parents(self):
        with tempfile.TemporaryDirectory(dir=".") as root:
            leaf = os.path.join(root, "a", "b")
            os.makedirs(leaf)
            self.gendir(leaf)
            parent_init = os.path.join(root, "a", "__init__.py")
            with open(parent_init, "w") as fp:
                print("# handwritten", file=fp)

            runner = CliRunner()
            preview = runner.invoke(cli, ["diff", "--skip-parents", root])
            self.assertEqual(preview.exit_code, 0, preview.output)
            self.assertIn("+from .xxx import *", preview.output)
            self.assertNotIn("+from . import", preview.output)
            result = runner.invoke(cli, ["generate", "--skip-parents", root])
            self.assertEqual(result.exit_code, 0, result.output)
            self.assertFalse(os.path.exists(os.path.join(root, "__init__.py")))
            with open(parent_init) as fp:
                self.assertEqual(fp.read(), "# handwritten\n")
            with open(os.path.join(leaf, "__init__.py")) as fp:
                self.assertIn("from .xxx import *", fp.read())
            self.assertEqual(gen.diff(gen.dig(root), root, skip_parents=True), [])

    def test_parent_imports_by_default(self):
        with tempfile.TemporaryDirectory(dir=".") as root:
            leaf = os.path.join(root, "child")
            os.mkdir(leaf)
            self.gendir(leaf)
            gen.generate(gen.dig(root), root)
            with open(os.path.join(root, "__init__.py")) as fp:
                self.assertIn("from . import child", fp.read())

    def test_clear(self):
        with tempfile.TemporaryDirectory(dir=".") as tmpd:
            self.gendir(tmpd)
            gen.generate(gen.dig(tmpd), tmpd)
            gen.clear(tmpd)
            self.assertFalse(
                os.path.exists(os.path.join(tmpd, "__init__.py")), "initpy"
            )

    def test_importall1(self):
        with tempfile.TemporaryDirectory(dir=".") as tmpd:
            self.gendir(tmpd)
            mod = gen.importall(tmpd)
            self.assertTrue(isinstance(mod, types.ModuleType), "module")
            self.assertTrue(hasattr(mod, "a"), "a exists")
            self.assertFalse(hasattr(mod, "c"), "c does not exists")
            self.assertTrue(mod.a, "true")
            self.assertFalse(mod.b, "false")

    @unittest.skip("?!")
    def test_importall2(self):
        with tempfile.TemporaryDirectory(dir=".") as tmpd:
            self.gendir(tmpd)
            with open(os.path.join(tmpd, "zzz.py"), "w") as tmpfp:
                print('print("hello zzz")', file=tmpfp)
                print("b = True", file=tmpfp)
            os.mkdir(os.path.join(tmpd, "hello"))
            os.mkdir(os.path.join(tmpd, "world"))
            with open(os.path.join(tmpd, "hello", "xyz.py"), "w") as tmpfp:
                print('print("hello xyz")', file=tmpfp)
                print("d = True", file=tmpfp)

            mod = gen.importall(tmpd)
            self.assertTrue(hasattr(mod, "hello"), "hello exists")
            self.assertFalse(hasattr(mod, "world"), "world does not exists")
            self.assertTrue(mod.hello.d, "true")

    def test_diff(self):
        with tempfile.TemporaryDirectory(dir=".") as tmpd:
            self.gendir(tmpd)
            with open(os.path.join(tmpd, "__init__.py"), "w") as tmpfp:
                print("from .xyz import *", file=tmpfp)
            diff = gen.diff(gen.dig(tmpd), tmpd)
            self.assertIn("-from .xyz import *", diff, "xyz")
            self.assertIn("+from .xxx import *", "\n".join(diff), "xxx")

            os.unlink(os.path.join(tmpd, "__init__.py"))
            diff = gen.diff(gen.dig(tmpd), tmpd)
            self.assertIn("+from .xxx import *", "\n".join(diff), "xxx")

            gen.generate(gen.dig(tmpd), tmpd)
            diff = gen.diff(gen.dig(tmpd), tmpd)
            self.assertEqual(0, len(diff), "generated")
