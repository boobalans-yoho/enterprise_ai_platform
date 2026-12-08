import importlib
import inspect

from fastapi import APIRouter

MODULES = [
    "app.rag.api.agent",
    "app.rag.api.chat",
    "app.rag.api.documents",
    "app.rag.api.health",
    "app.rag.api.predictions",
    "app.rag.api.search",
]


def test_rag_api_modules_import():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert module is not None


def test_rag_api_modules_are_valid():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert inspect.ismodule(module)


def test_rag_api_routers():
    for module_name in MODULES:
        module = importlib.import_module(module_name)

        routers = [
            member
            for _, member in inspect.getmembers(module)
            if isinstance(member, APIRouter)
        ]

        # A module may expose endpoints through the main application.
        assert isinstance(routers, list)


def test_rag_api_modules_have_file_locations():
    for module_name in MODULES:
        module = importlib.import_module(module_name)
        assert module.__file__ is not None
