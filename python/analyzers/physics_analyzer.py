"""AEGIS Wrapper — PhysicsAnalyzer"""
from ._loader import load_uap_class

try:
    PhysicsAnalyzer = load_uap_class("physics_analyzer.py", "PhysicsAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load PhysicsAnalyzer: {e}")

    class PhysicsAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "PhysicsAnalyzer"}
