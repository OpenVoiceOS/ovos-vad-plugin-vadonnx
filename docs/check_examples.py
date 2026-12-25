"""Compare the tables and examples in the pages with the source files.

Standard library only, and nothing of the package is imported or run. The model
names, frames, default thresholds, licences and the default provider are compared
with the vadonnx source when it is present: in ``$VADONNX_SRC`` (a vadonnx
checkout) or in an installed vadonnx.
"""
import ast
import importlib.util
import json
import operator
import os
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = "ovos-vad-plugin-vadonnx"
# read from the plugin section by VADEngine and OVOSVADFactory, not by this package
BASE_KEYS = {"padding_duration_ms", "frame_duration_ms", "thresh", "fallback_module"}
# defaults of VADEngine in ovos_plugin_manager/templates/vad.py
TRIM_DEFAULTS = {"padding_duration_ms": "300", "frame_duration_ms": "30", "thresh": "0.8"}
# licence identifier in the vadonnx registry -> name in docs/models.md
LICENCES = {"MIT": "MIT", "Apache-2.0": "Apache-2.0",
            "Apache-2.0 with TEN additional conditions": "Apache-2.0 with additional conditions",
            "FunASR Model License 1.1": "FunASR Model Open Source License",
            "NVIDIA-OpenModelLicense": "NVIDIA Open Model License"}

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


def assignments(tree):
    """Module level ``name = value`` nodes of a parsed source file."""
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            out[node.targets[0].id] = node.value
        elif isinstance(node, ast.AnnAssign):
            out[node.target.id] = node.value
    return out


def parse(path):
    return ast.parse(path.read_text(encoding="utf-8"))


def number(node, names):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        return number(names[node.id], names)
    ops = {ast.Add: operator.add, ast.Div: operator.truediv}
    return ops[type(node.op)](number(node.left, names), number(node.right, names))


def fields(node, names):
    """Keyword arguments of a registry entry: a call, ``replace(...)``, a name or ``x.field``."""
    if isinstance(node, ast.Name):
        return fields(names[node.id], names)
    if isinstance(node, ast.Attribute):
        return fields(fields(node.value, names)[node.attr], names)
    own = {k.arg: k.value for k in node.keywords if k.arg}
    if getattr(node.func, "id", "") == "replace":
        return {**fields(node.args[0], names), **own}
    return own


def init_default(tree, argument):
    """Value of a keyword-only argument default of the ``__init__`` of a backend."""
    init = next(n for n in ast.walk(tree)
                if isinstance(n, ast.FunctionDef) and n.name == "__init__")
    defaults = {a.arg: d for a, d in zip(init.args.kwonlyargs, init.args.kw_defaults)}
    return number(defaults[argument], assignments(tree))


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
# set by vadonnx when the key is not in the config; the plugin gives them no default
VADONNX_DEFAULTS = {"threshold": "set by the model", "revision": "set by vadonnx",
                    "cache_dir": "`$XDG_DATA_HOME/vadonnx`", "signature": "none"}
for key, default in VADONNX_DEFAULTS.items():
    check(table.get(key) == default,
          f"README default {key} is {table.get(key)}, expected {default}")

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

# silence trimming table
trim = {r[0].strip("`"): r[1] for r in rows("docs/speech-detection.md", "Key")}
check(trim == TRIM_DEFAULTS, f"docs/speech-detection.md trimming table is {trim}")

# block lengths: every model row agrees with the row of its family
families = {r[0].strip("`"): r[1] for r in rows("docs/speech-detection.md", "Model family")}
model_rows = {r[0].strip("`"): r[1:] for r in rows("docs/models.md", "Model")}
for name, (_, block, _, _) in model_rows.items():
    expected = families.get(name.split("-")[0], "none")
    check(block == expected, f"{name}: block {block} in docs/models.md, {expected} "
          "in docs/speech-detection.md")
missing = set(families) - {name.split("-")[0] for name in model_rows}
check(not missing, f"block families with no model row: {sorted(missing)}")

# model table, against the vadonnx source
package = None
if os.environ.get("VADONNX_SRC"):
    package = Path(os.environ["VADONNX_SRC"]) / "vadonnx"
else:
    spec = importlib.util.find_spec("vadonnx")
    if spec and spec.origin:
        package = Path(spec.origin).parent
if package:
    registry = assignments(parse(package / "registry.py"))
    entries = {k.value: v for k, v in zip(registry["BUILTIN"].keys, registry["BUILTIN"].values)}
    check(set(model_rows) == set(entries),
          f"docs/models.md differs from vadonnx: {sorted(set(model_rows) ^ set(entries))}")
    for name in sorted(set(model_rows) & set(entries)):
        model = fields(entries[name], registry)
        signature = fields(model["signature"], registry)
        frame = number(signature["frame_size"], registry) / number(signature["sample_rate"], registry)
        backend = model["backend"].value if "backend" in model else "onnx"
        path = package / ("onnx_backend.py" if backend == "onnx" else f"backends/{backend}.py")
        source_row = [f"{round(frame * 1000)} ms",
                      str(init_default(parse(path), "threshold")),
                      LICENCES.get(model["license"].value, model["license"].value)]
        page_row = [model_rows[name][0], model_rows[name][2], model_rows[name][3]]
        check(page_row == source_row,
              f"{name}: frame, threshold, licence are {page_row}, vadonnx has {source_row}")
    provider = next(n.values[1].elts[0].value
                    for n in ast.walk(parse(package / "onnx_backend.py"))
                    if isinstance(n, ast.BoolOp) and getattr(n.values[0], "id", "") == "providers")
    check(table.get("providers") == f'`["{provider}"]`',
          f"README default providers {table.get('providers')} != {provider}")
    load = next(n for n in parse(package / "api.py").body
                if isinstance(n, ast.FunctionDef) and n.name == "load_vad")
    load_defaults = {a.arg: d for a, d in zip(load.args.kwonlyargs, load.args.kw_defaults)}
    for key in VADONNX_DEFAULTS:
        default = load_defaults[key]
        check(isinstance(default, ast.Constant) and default.value is None,
              f"vadonnx load_vad gives {key} a default")
    model_result = f"{len(model_rows)} model rows compared with {package}"
else:
    model_result = "model table not compared: no vadonnx source (set VADONNX_SRC)"

print(f"{len(keys)} config keys, default model {default_model}, {json_count} JSON blocks, "
      f"{python_count} Python blocks, {len(trim)} trimming keys; {model_result}")
for error in errors:
    print(f"DIFF {error}")
sys.exit(1 if errors else 0)
