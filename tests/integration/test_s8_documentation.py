"""Final documentation examples and preservation of the accepted prior project."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

from tests.evidence import original_bytes
from tests.support import CLI, METRICS, ROOT


class FinalDocumentationTests(unittest.TestCase):
    def test_required_documents_and_actual_public_inventory(self):
        required = ("docs/API.md", "docs/USERGUIDE.md", "docs/DEVELOPMENT.md", "CHANGELOG.md", "CONTRIBUTING.md", "SECURITY.md", "DEMO_GUIDE.md", "SPRINT8_CONTRACTS.md")
        for name in required: self.assertGreater((ROOT / name).stat().st_size, 100, name)
        api = (ROOT / "docs/API.md").read_text(encoding="utf-8")
        inventory = json.loads((ROOT / "verification/sprint8_api_inventory.json").read_text())
        self.assertEqual(len(inventory["modules"]), 35)
        for module in inventory["modules"]:
            self.assertIn(module["module"], api)
            tree = ast.parse((ROOT / module["file"]).read_text(encoding="utf-8"))
            self.assertTrue(ast.get_docstring(tree), module["module"])
            if not module["internal_module"]:
                for symbol in module["symbols"]:
                    self.assertIn(symbol["name"], api)
                    for method in symbol["methods"]: self.assertIn(method["name"], api)
        self.assertIn("```mermaid", api)
        self.assertIn("1000000", api)
        METRICS["s8_document_inventory"] = {"runtime_modules": 35, "required_documents": list(required), "module_docstrings": 35}

    def test_api_fenced_python_examples_actually_execute(self):
        api = (ROOT / "docs/API.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```python\n(.*?)```", api, re.S)
        self.assertGreaterEqual(len(blocks), 6)
        namespace = {}
        for index, code in enumerate(blocks):
            with self.subTest(block=index + 1): exec(compile(code, f"docs/API.md block{index+1}", "exec"), namespace)
        METRICS["s8_executed_api_examples"] = len(blocks)

    def test_documented_demo_uses_real_installed_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            destination = Path(folder) / "demo"
            result = subprocess.run([sys.executable, "-B", str(ROOT / "docs/examples/demo.py"), "--cli", str(CLI), "--work-dir", str(destination)], cwd=folder, capture_output=True, timeout=60)
            self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
            record = json.loads((destination / "demo_results.json").read_text())
            self.assertEqual(record["status"], "PASSED")
            self.assertEqual(len(record["modes"]), 6)
            self.assertTrue(record["gcm_tamper_preserved_output"])
            self.assertTrue(record["hmac_tamper_rejected"])
            self.assertTrue(record["raw_key_no_salt"])
            self.assertTrue(all(c["exit_code"] in (0, 1) for c in record["commands"]))
            METRICS["s8_documented_demo"] = {k:v for k,v in record.items() if k != "commands"}

    def test_original_requirements_prior_151_ids_and_68_results_preserved(self):
        base = json.loads((ROOT / "verification/sprint8_baseline.json").read_text())
        self.assertEqual(base["head"], "a0f3223baef286e43720199fcb0d00fdf81154ac")
        self.assertEqual(len(base["untracked"]), 68)
        changed_runtime = {"src/cryptocore/file_io.py", "src/cryptocore/cli.py", "src/cryptocore/dgst.py"}
        protected = {n:h for n,h in base["sha256"].items() if n.startswith(("requirements/", "verification/", "src/")) and n not in changed_runtime}
        for name, expected in protected.items():
            data = original_bytes(name) if name.startswith("verification/") else (ROOT / name).read_bytes()
            if name == "src/cryptocore/__init__.py":
                data = data.replace(b'__version__ = "1.0.0"', b'__version__ = "0.3.0"')
            self.assertEqual(hashlib.sha256(data).hexdigest(), expected, name)
        for name in base["untracked"]:
            self.assertEqual(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), base["sha256"][name], name)
        ids = set()
        for path in (ROOT / "tests").rglob("test*.py"):
            module = ".".join(path.relative_to(ROOT).with_suffix("").parts)
            for cls in ast.parse(path.read_text(encoding="utf-8")).body:
                if isinstance(cls, ast.ClassDef):
                    ids.update(f"{module}.{cls.name}.{method.name}" for method in cls.body if isinstance(method, ast.FunctionDef) and method.name.startswith("test_"))
        old = json.loads((ROOT / "verification/sprint7_wheel_tests.json").read_text())
        self.assertEqual(len(old["passed_ids"]), 151)
        self.assertTrue(set(old["passed_ids"]) <= ids)
        # Every semantic IO change is limited to checked writes. All old code
        # outside the private helper is compared as AST to the accepted commit.
        old_code = subprocess.check_output(["git", "show", base["head"] + ":src/cryptocore/file_io.py"], cwd=ROOT).decode("utf-8")
        current = ast.parse((ROOT / "src/cryptocore/file_io.py").read_text(encoding="utf-8"))
        class UndoCheckedWrite(ast.NodeTransformer):
            def visit_Call(self, node):
                node = self.generic_visit(node)
                if isinstance(node.func, ast.Name) and node.func.id == "_write":
                    return ast.Call(func=ast.Attribute(value=node.args[0], attr="write", ctx=ast.Load()), args=[node.args[1]], keywords=[])
                return node
        current.body = [n for n in current.body if not (isinstance(n, ast.FunctionDef) and n.name == "_write")]
        normalized = UndoCheckedWrite().visit(current)
        self.assertEqual(ast.dump(normalized), ast.dump(ast.parse(old_code)))
        class UndoParser(ast.NodeTransformer):
            def visit_Call(self, node):
                node = self.generic_visit(node)
                if isinstance(node.func, ast.Name) and node.func.id == "_ArgumentParser":
                    node.func = ast.Attribute(value=ast.Name(id="argparse", ctx=ast.Load()), attr="ArgumentParser", ctx=ast.Load())
                return node
        for filename in ("cli.py", "dgst.py"):
            path = "src/cryptocore/" + filename
            tree = ast.parse((ROOT / path).read_text(encoding="utf-8"))
            tree.body = [n for n in tree.body if not (isinstance(n, ast.ClassDef) and n.name == "_ArgumentParser")
                         and not (isinstance(n, ast.ImportFrom) and n.module == "cli" and [a.name for a in n.names] == ["_ArgumentParser"])]
            original = subprocess.check_output(["git", "show", base["head"] + ":" + path], cwd=ROOT).decode("utf-8")
            self.assertEqual(ast.dump(UndoParser().visit(tree)), ast.dump(ast.parse(original)), path)
        METRICS["s8_preservation"] = {"legacy_untracked": 68, "prior_151_ids_retained": True, "protected_files": len(protected), "runtime_changes_only_checked_writes_and_parser_diagnostics": True}
