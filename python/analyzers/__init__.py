"""AEGIS Analyzers — Wraps uap-analysis engine."""
import sys
import os

# Add uap-analysis src to path for direct imports
UAP_ANALYSIS_PATHS = [
    # Development path
    "/home/user/RAID/Development/Projects/00_github/uap-analysis/src",
    # Fallback: bundled copy
    os.path.join(os.path.dirname(os.path.dirname(__file__)), "uap-analysis", "src"),
]

for path in UAP_ANALYSIS_PATHS:
    if os.path.isdir(path) and path not in sys.path:
        sys.path.insert(0, path)
        break
