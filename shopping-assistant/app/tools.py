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

# Simulated database of registered user IDs
REGISTERED_USERS = {"user123", "user456", "customer_prime", "buyer_bob"}

# Valid discount codes and their descriptions
VALID_CODES = {
    "WELCOME50": "50% off discount",
    "SUMMER20": "20% off discount",
}

# Global in-memory tracking of redeemed discount codes
REDEEMED_CODES = set()

# In-memory tracking of user loyalty points
LOYALTY_POINTS = {
    "user123": 100,
    "user456": 250,
    "customer_prime": 1000,
    "buyer_bob": 0,
}


def redeem_discount_code(user_id: str, code: str) -> str:
    """Redeems a single-use discount code for a registered user.

    Args:
        user_id: The registered user ID of the customer.
        code: The discount code to redeem (e.g., WELCOME50, SUMMER20).

    Returns:
        A status message indicating success or details of the failure.
    """
    if not user_id:
        return "Error: A registered user ID is required to redeem a discount code."

    if user_id not in REGISTERED_USERS:
        return f"Error: User ID '{user_id}' is not a registered customer."

    upper_code = code.strip().upper()

    if upper_code not in VALID_CODES:
        return f"Error: Discount code '{code}' is invalid."

    if upper_code in REDEEMED_CODES:
        return f"Error: Discount code '{upper_code}' has already been redeemed and cannot be used again."

    # Mark as redeemed and return success
    REDEEMED_CODES.add(upper_code)
    return (
        f"Success: Code '{upper_code}' ({VALID_CODES[upper_code]}) successfully "
        f"redeemed for user '{user_id}'."
    )


def award_loyalty_points(user_id: str, points: int) -> str:
    """Awards loyalty points to a registered user's account after a successful purchase.

    Args:
        user_id: The registered user ID of the customer.
        points: The number of points to award (must be a positive integer).

    Returns:
        A status message indicating success or details of the failure.
    """
    if not user_id:
        return "Error: A registered user ID is required to award loyalty points."

    if user_id not in REGISTERED_USERS:
        return f"Error: User ID '{user_id}' is not a registered customer."

    if not isinstance(points, int):
        return f"Error: Points must be of type 'int', received type '{type(points).__name__}'."

    if points <= 0:
        return f"Error: Points to award must be greater than 0. Received: {points}."

    if points > 1000:
        return f"Error: Cannot award more than 1000 points in a single transaction. Received: {points}."

    if user_id not in LOYALTY_POINTS:
        LOYALTY_POINTS[user_id] = 0

    LOYALTY_POINTS[user_id] += points
    return (
        f"Success: Awarded {points} loyalty points to user '{user_id}'. "
        f"New balance: {LOYALTY_POINTS[user_id]} points."
    )
