"""AEGIS Wrapper — MotionAnalyzer"""
from ._loader import load_uap_class

try:
    MotionAnalyzer = load_uap_class("motion_analyzer.py", "MotionAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load MotionAnalyzer: {e}")

    class MotionAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "MotionAnalyzer"}
