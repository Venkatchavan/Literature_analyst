"""LLM client for interacting with Llama models via Ollama."""

import logging
import requests
import json
from typing import Dict, Any, Optional, List, Generator
import time

# Try to import config, use fallback if not available
try:
    from ..utils.config import MODEL_CONFIG
except ImportError:
    # Fallback configuration
    MODEL_CONFIG = {
        "llm": {
            "model_name": "llama3.1:8b-instruct-q3_K_M",
            "base_url": "http://localhost:11434",
            "temperature": 0.1,
            "max_tokens": 2048,
        }
    }

logger = logging.getLogger(__name__)

class LlamaClient:
    """Client for interacting with Llama models through Ollama API."""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the Llama client.
        
        Args:
            config: Configuration dictionary for the LLM
        """
        self.config = config or MODEL_CONFIG["llm"]
        self.base_url = self.config["base_url"]
        self.model_name = self.config["model_name"]
        self.default_params = {
            "temperature": self.config.get("temperature", 0.1),
            "max_tokens": self.config.get("max_tokens", 2048),
        }
    
    def generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        """
        Generate text using the Llama model.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional generation parameters
            
        Returns:
            Generated text response
        """
        try:
            # Prepare the request
            data = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": False,
                "options": {
                    **self.default_params,
                    **kwargs
                }
            }
            
            if system_prompt:
                data["system"] = system_prompt
            
            # Make the request
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=data,
                timeout=300  # 5 minute timeout
            )
            
            response.raise_for_status()
            result = response.json()
            
            return result.get("response", "").strip()
            
        except Exception as e:
            logger.error(f"Failed to generate text: {str(e)}")
            raise
    
    def chat(
        self, 
        messages: List[Dict[str, str]], 
        **kwargs
    ) -> str:
        """
        Chat with the model using a conversation format.
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            **kwargs: Additional generation parameters
            
        Returns:
            Generated response
        """
        try:
            data = {
                "model": self.model_name,
                "messages": messages,
                "stream": False,
                "options": {
                    **self.default_params,
                    **kwargs
                }
            }
            
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=data,
                timeout=300
            )
            
            response.raise_for_status()
            result = response.json()
            
            return result.get("message", {}).get("content", "").strip()
            
        except Exception as e:
            logger.error(f"Failed to chat: {str(e)}")
            raise
    
    def stream_generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Generator[str, None, None]:
        """
        Generate text with streaming response.
        
        Args:
            prompt: User prompt
            system_prompt: Optional system prompt
            **kwargs: Additional generation parameters
            
        Yields:
            Text chunks as they are generated
        """
        try:
            data = {
                "model": self.model_name,
                "prompt": prompt,
                "stream": True,
                "options": {
                    **self.default_params,
                    **kwargs
                }
            }
            
            if system_prompt:
                data["system"] = system_prompt
            
            response = requests.post(
                f"{self.base_url}/api/generate",
                json=data,
                stream=True,
                timeout=300
            )
            
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        if "response" in chunk:
                            yield chunk["response"]
                        if chunk.get("done", False):
                            break
                    except json.JSONDecodeError:
                        continue
                        
        except Exception as e:
            logger.error(f"Failed to stream generate: {str(e)}")
            raise
    
    def is_model_available(self) -> bool:
        """
        Check if the model is available in Ollama.
        
        Returns:
            True if model is available, False otherwise
        """
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=10)
            response.raise_for_status()
            
            models = response.json().get("models", [])
            available_models = [model["name"] for model in models]
            
            return self.model_name in available_models
            
        except Exception as e:
            logger.error(f"Failed to check model availability: {str(e)}")
            return False
    
    def pull_model(self) -> bool:
        """
        Pull the model if it's not available locally.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Pulling model {self.model_name}...")
            
            data = {"name": self.model_name}
            response = requests.post(
                f"{self.base_url}/api/pull",
                json=data,
                stream=True,
                timeout=1800  # 30 minute timeout for model pulling
            )
            
            response.raise_for_status()
            
            # Monitor the pulling progress
            for line in response.iter_lines():
                if line:
                    try:
                        chunk = json.loads(line)
                        if "status" in chunk:
                            logger.info(f"Pull status: {chunk['status']}")
                        if chunk.get("status") == "success":
                            logger.info(f"Successfully pulled model {self.model_name}")
                            return True
                    except json.JSONDecodeError:
                        continue
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to pull model: {str(e)}")
            return False
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        Get information about the model.
        
        Returns:
            Dictionary with model information
        """
        try:
            response = requests.post(
                f"{self.base_url}/api/show",
                json={"name": self.model_name},
                timeout=10
            )
            
            response.raise_for_status()
            return response.json()
            
        except Exception as e:
            logger.error(f"Failed to get model info: {str(e)}")
            return {"error": str(e)}
    
    def test_connection(self) -> bool:
        """
        Test connection to Ollama server.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            response.raise_for_status()
            return True
        except Exception:
            return False
    
    def ensure_model_ready(self) -> bool:
        """
        Ensure the model is ready for use.
        
        Returns:
            True if model is ready, False otherwise
        """
        # Test connection first
        if not self.test_connection():
            logger.error("Cannot connect to Ollama server")
            return False
        
        # Check if model is available
        if not self.is_model_available():
            logger.info(f"Model {self.model_name} not found locally, attempting to pull...")
            if not self.pull_model():
                logger.error(f"Failed to pull model {self.model_name}")
                return False
        
        logger.info(f"Model {self.model_name} is ready")
        return True
