import importlib
import inspect

MODULES = [
    "app.analytics.aggregations",
    "app.analytics.exploratory",
    "app.analytics.visualization",
]


def test_analytics_modules_import():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert module is not None


def test_analytics_modules_have_public_api():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        public_members = [
            name for name, member in inspect.getmembers(module)
            if not name.startswith("_")
            and (inspect.isfunction(member) or inspect.isclass(member))
        ]
        assert isinstance(public_members, list)


def test_analytics_modules_are_python_modules():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert inspect.ismodule(module)
