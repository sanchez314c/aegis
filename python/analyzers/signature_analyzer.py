"""AEGIS Wrapper — SignatureAnalyzer"""
from ._loader import load_uap_class

try:
    SignatureAnalyzer = load_uap_class("signature_analyzer.py", "SignatureAnalyzer")
except ImportError as e:
    import warnings
    warnings.warn(f"Could not load SignatureAnalyzer: {e}")

    class SignatureAnalyzer:
        """Stub — original analyzer not available."""
        def __init__(self, config=None):
            self.config = config or {}
        def analyze(self, frames, metadata):
            return {"error": "Analyzer not available", "analyzer": "SignatureAnalyzer"}
