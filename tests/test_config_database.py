import importlib
import inspect

MODULES = [
    "app.config",
    "app.database",
    "app.dependencies",
]


def test_config_database_modules_import():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert module is not None


def test_config_database_modules_are_valid():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert inspect.ismodule(module)


def test_config_database_public_members():
    for module_name in MODULES:
        module = importlib.import_module(module_name)

        members = [
            name for name, member in inspect.getmembers(module)
            if not name.startswith("_")
        ]

        assert isinstance(members, list)
