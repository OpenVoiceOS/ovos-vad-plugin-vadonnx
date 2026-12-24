"""Compare the tables and examples in the pages with the source files.

Standard library only, and nothing of the package is imported or run. The model
names are compared with the vadonnx registry when its source is present: in
``$VADONNX_SRC`` (a vadonnx checkout) or in an installed vadonnx.
"""
import ast
import importlib.util
import json
import os
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = "ovos-vad-plugin-vadonnx"
# read from the plugin section by VADEngine and OVOSVADFactory, not by this package
BASE_KEYS = {"padding_duration_ms", "frame_duration_ms", "thresh", "fallback_module"}

errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


def rows(page, first_header):
    """Body rows of the table whose first column header is ``first_header``."""
    out, inside = [], False
    for line in (ROOT / page).read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not line.startswith("|"):
            inside = False
        elif cells[0] == first_header:
            inside = True
        elif inside and not set(cells[0]) <= {"-"}:
            out.append(cells)
    return out


def blocks(page, lang):
    text = (ROOT / page).read_text(encoding="utf-8")
    return re.findall(rf"^```{lang}\n(.*?)^```", text, re.S | re.M)


source = (ROOT / "ovos_vad_plugin_vadonnx/__init__.py").read_text(encoding="utf-8")
tree = ast.parse(source)
default_model = next(n.value.value for n in tree.body
                     if isinstance(n, ast.Assign) and n.targets[0].id == "DEFAULT_MODEL")
cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "VadonnxVAD")
methods = {n.name for n in cls.body if isinstance(n, ast.FunctionDef)}
attrs = {n.attr for n in ast.walk(cls) if isinstance(n, ast.Attribute)
         and isinstance(n.ctx, ast.Store) and getattr(n.value, "id", "") == "self"}
forwarded = next(n.iter for n in ast.walk(cls)
                 if isinstance(n, ast.For) and isinstance(n.iter, ast.Tuple))
keys = {"model"} | {e.value for e in forwarded.elts}

project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
entry_points = project["entry-points"]["opm.VAD"]

# config key table
table = {r[0].strip("`"): r[1] for r in rows("README.md", "Key")}
check(set(table) == keys, f"README keys {sorted(table)} != code keys {sorted(keys)}")
check(table.get("model") == f"`{default_model}`",
      f"README default model {table.get('model')} != {default_model}")

# entry point and config blocks
check(list(entry_points) == [PLUGIN], f"entry points are {list(entry_points)}")
pages = ["README.md"] + sorted(str(p.relative_to(ROOT)) for p in (ROOT / "docs").glob("*.md"))
json_count = python_count = 0
for page in pages:
    for block in blocks(page, "json"):
        json_count += 1
        vad = json.loads(block)["listener"]["VAD"]
        check(vad["module"] in entry_points, f"{page}: unknown module {vad['module']}")
        unknown = set(vad.get(vad["module"], {})) - keys - BASE_KEYS
        check(not unknown, f"{page}: unknown config keys {sorted(unknown)}")

# install requirement
requirement = next(d for d in project["dependencies"] if d.startswith("vadonnx"))
check(f"`{requirement}`" in (ROOT / "README.md").read_text(encoding="utf-8"),
      f"README does not name the requirement {requirement}")
check("fsmn" in project["optional-dependencies"], "no fsmn extra in pyproject.toml")

# Python examples: syntax, members and printed values
tests = (ROOT / "test/test_plugin.py").read_text(encoding="utf-8")
default_threshold = re.search(r"assert vad\.threshold == ([\d.]+)", tests).group(1)
members = methods | attrs | {"extract_speech"}
for page in pages:
    for block in blocks(page, "python"):
        python_count += 1
        for node in ast.walk(ast.parse(block)):
            if isinstance(node, ast.Attribute) and getattr(node.value, "id", "") == "vad":
                check(node.attr in members, f"{page}: VadonnxVAD has no {node.attr}")
        printed = dict(re.findall(r"print\(vad\.(model_name|threshold)\)\s+# (\S+)", block))
        model = re.search(r'"model": "([^"]+)"', block)
        model = model.group(1) if model else default_model
        check(printed.get("model_name", model) == model,
              f"{page}: prints model {printed.get('model_name')}, loads {model}")
        check(printed.get("threshold", default_threshold) == default_threshold,
              f"{page}: prints threshold {printed.get('threshold')}, test asserts {default_threshold}")
        for value in re.findall(r"print\((?!vad\.(?:model_name|threshold)).*# (\S+)", block):
            check(value == "True", f"{page}: prints {value}, the tests assert True")

# member table
for member, _ in rows("docs/python.md", "Member"):
    name = member.strip("`").split("(")[0]
    check(name in members, f"docs/python.md: VadonnxVAD has no {name}")

# model names, against the vadonnx registry
documented = [r[0].strip("`") for r in rows("docs/models.md", "Model")]
registry = None
if os.environ.get("VADONNX_SRC"):
    registry = Path(os.environ["VADONNX_SRC"]) / "vadonnx/registry.py"
else:
    spec = importlib.util.find_spec("vadonnx")
    if spec and spec.origin:
        registry = Path(spec.origin).parent / "registry.py"
if registry:
    builtin = next(n.value for n in ast.parse(registry.read_text(encoding="utf-8")).body
                   if isinstance(n, ast.AnnAssign) and n.target.id == "BUILTIN")
    names = {k.value for k in builtin.keys}
    check(set(documented) == names,
          f"docs/models.md differs from vadonnx: {sorted(set(documented) ^ names)}")
    model_result = f"{len(documented)} model names compared with {registry}"
else:
    model_result = "model names not compared: no vadonnx source (set VADONNX_SRC)"

print(f"{len(keys)} config keys, default model {default_model}, {json_count} JSON blocks, "
      f"{python_count} Python blocks; {model_result}")
for error in errors:
    print(f"DIFF {error}")
sys.exit(1 if errors else 0)
