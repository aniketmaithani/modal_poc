"""
Unit Tests for Modal Inference API
"""

import pytest
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.config import settings
from src.auth import AuthHandler
from src.models import PromptRequest, InferenceJob


class TestConfig:
    """Test configuration module"""

    def test_settings_loaded(self):
        """Test that settings are loaded"""
        assert settings.api.title
        assert settings.api.version
        assert settings.models.supported_models

    def test_supported_models(self):
        """Test supported models configuration"""
        models = settings.models.supported_models
        assert len(models) > 0
        assert "llama3.2" in models or "phi3" in models or "mistral" in models


class TestAuth:
    """Test authentication module"""

    def test_hash_password(self):
        """Test password hashing"""
        password = "test_password"
        hashed = AuthHandler.hash_password(password)

        assert hashed != password
        assert len(hashed) > 20

    def test_verify_password(self):
        """Test password verification"""
        password = "test_password"
        hashed = AuthHandler.hash_password(password)

        assert AuthHandler.verify_password(password, hashed) is True
        assert AuthHandler.verify_password("wrong_password", hashed) is False

    def test_create_token(self):
        """Test JWT token creation"""
        data = {"sub": "test_user", "role": "user"}
        token = AuthHandler.create_access_token(data)

        assert token
        assert isinstance(token, str)
        assert len(token) > 50

    def test_decode_token(self):
        """Test JWT token decoding"""
        data = {"sub": "test_user", "role": "user"}
        token = AuthHandler.create_access_token(data)

        decoded = AuthHandler.decode_token(token)

        assert decoded["sub"] == "test_user"
        assert decoded["role"] == "user"
        assert "exp" in decoded
        assert "iat" in decoded


class TestModels:
    """Test data models"""

    def test_prompt_request_valid(self):
        """Test valid prompt request"""
        prompt = PromptRequest(prompt="Test prompt", model="llama3.2")

        assert prompt.prompt == "Test prompt"
        assert prompt.model == "llama3.2"

    def test_prompt_request_strips_whitespace(self):
        """Test that whitespace is stripped from prompts"""
        prompt = PromptRequest(prompt="  Test prompt  ", model="llama3.2")

        assert prompt.prompt == "Test prompt"

    def test_prompt_request_invalid_empty(self):
        """Test that empty prompts are rejected"""
        with pytest.raises(ValueError):
            PromptRequest(prompt="", model="llama3.2")

    def test_inference_job_valid(self):
        """Test valid inference job"""
        job = InferenceJob(
            prompts=[
                PromptRequest(prompt="Test 1", model="llama3.2"),
                PromptRequest(prompt="Test 2", model="phi3"),
            ]
        )

        assert len(job.prompts) == 2

    def test_inference_job_empty_prompts(self):
        """Test that empty prompt list is rejected"""
        with pytest.raises(ValueError):
            InferenceJob(prompts=[])


class TestIntegration:
    """Integration tests"""

    def test_full_auth_flow(self):
        """Test complete authentication flow"""
        # Authenticate user
        user = AuthHandler.authenticate_user(
            settings.admin.username, settings.admin.password
        )

        assert user is not None
        assert user["username"] == settings.admin.username

        # Create token
        token = AuthHandler.create_access_token(
            data={
                "sub": user["username"],
                "role": user["role"],
            }
        )

        assert token

        # Decode and verify token
        decoded = AuthHandler.decode_token(token)
        assert decoded["sub"] == user["username"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
