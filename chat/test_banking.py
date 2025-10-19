#!/usr/bin/env python3
"""
Test script for the banking system.
"""

import asyncio
from agent import AccountAgent

async def test_banking_system():
    """Test all the banking tools."""

    print("🏦 Testing Zaman Bank Management System")
    print("=" * 50)

    # Create account agent
    account_agent = AccountAgent()

    # Test cases
    test_requests = [
        "What is my current account balance?",
        "I want to transfer 1000 KZT to another account with memo 'test transfer'",
        "Deposit 5000 KZT into my account",
        "Withdraw 500 KZT from my account",
        "Show me my account statement for the last 30 days",
        "Pay a bill to 'Electric Company' for 2000 KZT due on 2024-11-15",
        "Set up a recurring monthly payment of 1500 KZT to 'Internet Provider'",
        "Analyze my spending for the last 30 days",
        "Check my account health",
        "Set a spending limit of 5000 KZT for category 3",
        "Create a savings goal called 'Vacation' for 50000 KZT",
        "Update my 'Vacation' savings goal progress to 10000 KZT"
    ]

    for i, request in enumerate(test_requests, 1):
        print(f"\n🧪 Test {i}: {request}")
        print("-" * 30)

        try:
            result = await account_agent.process_request(request)
            print(f"✅ Result: {result}")
        except Exception as e:
            print(f"❌ Error: {str(e)}")

        print("-" * 30)

    print("\n🎉 Banking system testing completed!")

if __name__ == "__main__":
    asyncio.run(test_banking_system())