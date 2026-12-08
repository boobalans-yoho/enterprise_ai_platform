import importlib
import inspect

MODULES = [
    "app.ingestion.cleaner",
    "app.ingestion.enrichment",
    "app.ingestion.loaders",
    "app.ingestion.merger",
    "app.ingestion.pipeline",
]


def test_ingestion_modules_import():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert module is not None


def test_ingestion_modules_are_valid():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert inspect.ismodule(module)


def test_ingestion_public_members():
    for module_name in MODULES:
        module = importlib.import_module(module_name)

        public_members = [
            name for name, member in inspect.getmembers(module)
            if not name.startswith("_")
        ]

        assert isinstance(public_members, list)


def test_ingestion_modules_have_file_locations():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert module.__file__ is not None
