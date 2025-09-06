"""AEGIS Wrapper — MLClassifier"""
from ._loader import load_uap_class

try:
    MLClassifier = load_uap_class("ml_classifier.py", "MLClassifier")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load MLClassifier: {e}")

    class MLClassifier:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "MLClassifier"}
