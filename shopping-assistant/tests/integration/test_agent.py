# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

# ruff: noqa: E402
from unittest.mock import MagicMock

import google.auth

google.auth.default = MagicMock(return_value=(None, "mock-project-id"))

from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import CustomGemini, root_agent
from app.tools import (
    LOYALTY_POINTS,
    REDEEMED_CODES,
    award_loyalty_points,
    redeem_discount_code,
)


def test_agent_stream(monkeypatch) -> None:
    """Integration test for the agent stream functionality."""
    from google.adk.models import LlmResponse

    async def mock_generate_content_async(*args, **kwargs):
        yield LlmResponse(
            content=types.Content(
                role="model",
                parts=[
                    types.Part.from_text(text="Hello! I am your shopping assistant.")
                ],
            )
        )

    monkeypatch.setattr(
        CustomGemini, "generate_content_async", mock_generate_content_async
    )

    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="test_user", app_name="test")
    runner = Runner(agent=root_agent, session_service=session_service, app_name="test")

    message = types.Content(
        role="user", parts=[types.Part.from_text(text="Hello, shopping assistant!")]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="test_user",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.SSE),
        )
    )
    assert len(events) > 0, "Expected at least one message"


# --- SECURITY AND BUSINESS LOGIC GUARDRAILS TESTS ---


def test_redeem_discount_success() -> None:
    """Verify that a registered user can successfully redeem a valid discount code."""
    REDEEMED_CODES.discard("WELCOME50")
    result = redeem_discount_code("user123", "WELCOME50")
    assert "Success" in result
    assert "WELCOME50" in REDEEMED_CODES


def test_redeem_discount_unregistered_user() -> None:
    """Verify that an unregistered user ID is rejected."""
    result = redeem_discount_code("unknown_user", "WELCOME50")
    assert "Error" in result
    assert "not a registered customer" in result


def test_redeem_discount_invalid_code() -> None:
    """Verify that an invalid discount code is rejected."""
    result = redeem_discount_code("user123", "INVALIDCODE")
    assert "Error" in result
    assert "invalid" in result


def test_redeem_discount_single_use() -> None:
    """Verify that a code can only be redeemed once globally."""
    REDEEMED_CODES.discard("SUMMER20")

    # First redemption succeeds
    result1 = redeem_discount_code("user123", "SUMMER20")
    assert "Success" in result1

    # Second redemption of same code fails
    result2 = redeem_discount_code("user456", "SUMMER20")
    assert "Error" in result2
    assert "already been redeemed" in result2


def test_redeem_discount_empty_user() -> None:
    """Verify that empty user ID is rejected."""
    result = redeem_discount_code("", "WELCOME50")
    assert "Error" in result
    assert "user ID is required" in result


def test_award_loyalty_points_success() -> None:
    """Verify that positive loyalty points can be awarded to a registered user."""
    user = "user123"
    initial_points = LOYALTY_POINTS.get(user, 0)
    result = award_loyalty_points(user, 100)
    assert "Success" in result
    assert LOYALTY_POINTS[user] == initial_points + 100


def test_award_loyalty_points_negative() -> None:
    """Verify that negative points cannot be awarded (deduction exploit prevention)."""
    result = award_loyalty_points("user123", -50)
    assert "Error" in result
    assert "must be greater than 0" in result


def test_award_loyalty_points_over_limit() -> None:
    """Verify that single transaction limit (1000 points) is enforced."""
    result = award_loyalty_points("user123", 1001)
    assert "Error" in result
    assert "Cannot award more than 1000" in result


def test_award_loyalty_points_invalid_type() -> None:
    """Verify that non-integer points parameters are rejected."""
    result = award_loyalty_points("user123", "100")
    assert "Error" in result
    assert "must be of type 'int'" in result
