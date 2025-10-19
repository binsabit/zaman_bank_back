#!/usr/bin/env python3
"""
Test script for the inquiry system when arguments are missing.
"""

import asyncio
from agent import AccountAgent

async def test_inquiry_system():
    """Test the inquiry system for missing arguments."""

    print("🔍 Testing Banking Inquiry System")
    print("=" * 50)

    # Create account agent
    account_agent = AccountAgent()

    # Test cases with incomplete information
    test_requests = [
        "I want to transfer money",  # Missing amount
        "I need to deposit some money",  # Missing amount
        "I want to withdraw cash",  # Missing amount
        "I need to pay a bill",  # Missing payee, amount, due_date
        "Set up a recurring payment",  # Missing payee, amount, frequency
        "I want to create a savings goal",  # Missing goal_name, target_amount
        "Set a spending limit",  # Missing category_id, limit_amount
        "Check my budget for a category",  # Missing category_id
        "Update my savings goal progress",  # Missing goal_name, progress_amount
    ]

    for i, request in enumerate(test_requests, 1):
        print(f"\n🧪 Test {i}: {request}")
        print("-" * 30)

        try:
            result = await account_agent.process_request(request)
            print(f"📋 Response: {result}")
        except Exception as e:
            print(f"❌ Error: {str(e)}")

        print("-" * 30)

    print("\n🎉 Inquiry system testing completed!")

if __name__ == "__main__":
    asyncio.run(test_inquiry_system())