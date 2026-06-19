# ruff: noqa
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

from functools import cached_property
import os
import google.auth

from dotenv import load_dotenv

load_dotenv()

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import Client, types

from app.tools import award_loyalty_points, redeem_discount_code

try:
    _, project_id = google.auth.default()
except Exception:
    project_id = "mock-project-id"

os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "False"


class CustomGemini(Gemini):
    """Subclass of Gemini to explicitly initialize with an API key from environment."""

    api_key: str

    @cached_property
    def api_client(self) -> Client:
        from google.genai import Client

        return Client(api_key=self.api_key)

    @cached_property
    def _live_api_client(self) -> Client:
        from google.genai import Client

        return Client(api_key=self.api_key)


root_agent = Agent(
    name="root_agent",
    model=CustomGemini(
        model="gemini-2.5-flash-lite",
        api_key=os.environ.get("GEMINI_API_KEY", "mock-key-value-12345"),
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=(
        "You are a friendly and helpful AI shopping assistant for a retail store. "
        "Your goal is to guide customers with their purchases, help them redeem "
        "their discount codes, and award them loyalty points after successful purchases. "
        "To redeem a discount code, you MUST ask the user for their registered customer "
        "User ID and the discount code, then call the redeem_discount_code tool. "
        "To award loyalty points, call the award_loyalty_points tool with the customer's "
        "User ID and the points to award. Ensure you report success or failure details "
        "clearly to the customer."
    ),
    tools=[redeem_discount_code, award_loyalty_points],
)

app = App(
    root_agent=root_agent,
    name="app",
)
