import importlib
import inspect
import pkgutil
import re
import unittest

import spotipy

PARAM_RE = re.compile(r"^\s*:param\s+(?:[\w.\[\]]+\s+)?(\*{0,2}\w+):", re.MULTILINE)


def _modules():
    for info in pkgutil.iter_modules(spotipy.__path__):
        yield importlib.import_module(f"spotipy.{info.name}")


def _public_callables(module):
    for name, obj in vars(module).items():
        if name.startswith("_") or getattr(obj, "__module__", None) != module.__name__:
            continue
        if inspect.isfunction(obj):
            yield f"{module.__name__}.{name}", obj
        elif inspect.isclass(obj):
            for mname, member in vars(obj).items():
                if mname.startswith("_") and mname != "__init__":
                    continue
                if isinstance(member, (staticmethod, classmethod)):
                    member = member.__func__
                if inspect.isfunction(member):
                    yield f"{module.__name__}.{name}.{mname}", member


class TestDocstringParams(unittest.TestCase):
    def test_documented_params_exist_in_signature(self):
        problems = []
        for module in _modules():
            for qualname, func in _public_callables(module):
                doc = inspect.getdoc(func) or ""
                actual = set(inspect.signature(func).parameters)
                for documented in PARAM_RE.findall(doc):
                    if documented.lstrip("*") not in actual:
                        problems.append(f"{qualname}: :param {documented}:")
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
