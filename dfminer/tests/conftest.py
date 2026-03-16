"""
DFMiner test configuration.
Ensures PYTHONPATH includes dfminer root so `from src.xxx` imports work.
Pre-imports all SQLAlchemy models to ensure relationship strings resolve correctly.
"""
import sys
import os

# Add dfminer root to PYTHONPATH for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Pre-import all AI models so SQLAlchemy can resolve relationship strings
# (DFMinerAIQuery references "DFMinerAIFeedback" by string — both must be in registry)
import src.models.ai_query  # noqa: F401, E402
import src.models.ai_feedback  # noqa: F401, E402
import src.models.ai_training_corpus  # noqa: F401, E402
import src.models.ai_embedding  # noqa: F401, E402
