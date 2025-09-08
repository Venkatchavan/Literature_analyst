"""Configuration settings for the Literary Analyst Agent."""

import os
from pathlib import Path
from typing import Dict, Any

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
MODELS_DIR = PROJECT_ROOT / "models"
OUTPUTS_DIR = PROJECT_ROOT / "outputs"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
MODELS_DIR.mkdir(exist_ok=True)
OUTPUTS_DIR.mkdir(exist_ok=True)

# Model configurations
MODEL_CONFIG = {
    "llm": {
        "model_name": "llama3.1:8b-instruct-q3_K_M",
        "base_url": "http://localhost:11434",  # Ollama default
        "temperature": 0.1,
        "max_tokens": 2048,
    },
    "embeddings": {
        "model_name": "sentence-transformers/all-MiniLM-L6-v2",
        "dimension": 384,
    }
}

# Text processing configuration
TEXT_CONFIG = {
    "chunk_size": 1000,
    "chunk_overlap": 200,
    "min_chunk_length": 100,
    "separators": ["\n\n", "\n", ". ", "! ", "? ", " "],
}

# Vector database configuration
VECTOR_DB_CONFIG = {
    "collection_name": "literary_texts",
    "persist_directory": str(DATA_DIR / "chroma_db"),
    "distance_function": "cosine",
}

# Analysis configuration
ANALYSIS_CONFIG = {
    "max_retrieved_chunks": 20,
    "relevance_threshold": 0.7,
    "theme_keywords": {
        "isolation": ["isolation", "lonely", "solitude", "alone", "isolated", "alienation", "estranged"],
        "love": ["love", "romance", "passion", "affection", "devotion", "adoration"],
        "death": ["death", "dying", "mortal", "grave", "funeral", "deceased"],
        "power": ["power", "authority", "control", "dominance", "influence", "command"],
        "freedom": ["freedom", "liberty", "independence", "escape", "liberation"],
        "identity": ["identity", "self", "character", "personality", "nature"],
        "society": ["society", "social", "community", "civilization", "culture"],
        "nature": ["nature", "natural", "landscape", "environment", "wilderness"],
    }
}

# Workflow configuration
WORKFLOW_CONFIG = {
    "max_iterations": 10,
    "timeout_seconds": 300,
    "debug_mode": True,
}
