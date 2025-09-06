"""Dynamic loader for uap-analysis analyzers."""
import importlib.util
import os
import sys

# Locate uap-analysis source
UAP_SRC_PATHS = [
    "/home/user/RAID/Development/Projects/00_github/uap-analysis/src/analyzers",
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "uap-analysis", "src", "analyzers"),
]

_uap_analyzers_dir = None
for p in UAP_SRC_PATHS:
    if os.path.isdir(p):
        _uap_analyzers_dir = p
        break


def load_uap_class(module_filename: str, class_name: str):
    """Load a class from the uap-analysis analyzers directory."""
    if not _uap_analyzers_dir:
        raise ImportError("uap-analysis source not found")

    filepath = os.path.join(_uap_analyzers_dir, module_filename)
    if not os.path.isfile(filepath):
        raise ImportError(f"Analyzer file not found: {filepath}")

    # Create a unique module name to avoid conflicts
    mod_name = f"_uap_{module_filename.replace('.py', '')}"

    # Ensure the uap-analysis src is on path for internal imports
    uap_src = os.path.dirname(_uap_analyzers_dir)
    if uap_src not in sys.path:
        sys.path.insert(0, uap_src)

    spec = importlib.util.spec_from_file_location(mod_name, filepath)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)

    return getattr(mod, class_name)
