#!/usr/bin/env python3
"""
Demonstration of the banking inquiry system for missing arguments.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from chat.agent import AccountAgent
import json

def simulate_tool_call(agent, tool_name, args):
    """Simulate a tool call and show the inquiry response."""
    print(f"🔧 Calling tool: {tool_name}")
    print(f"📋 Arguments provided: {args}")

    # Simulate the tool execution
    dummy_input_list = []
    agent._execute_tool(tool_name, args, "test_call_id", dummy_input_list)

    if dummy_input_list:
        response = json.loads(dummy_input_list[0]['output'])
        if response.get('inquiry'):
            print("❓ Inquiry Response:")
            print(f"   {response['message']}")
        else:
            print("✅ Tool executed successfully!")
            print(f"   Result: {response}")

    print("-" * 50)

def main():
    """Demonstrate the inquiry system."""
    print("🏦 Zaman Bank - Inquiry System Demonstration")
    print("=" * 60)

    agent = AccountAgent()

    # Demonstration scenarios
    scenarios = [
        {
            "title": "💸 Transfer Money (Missing Amount)",
            "tool": "transfer_funds",
            "args": {"memo": "Payment to friend"}
        },
        {
            "title": "💰 Deposit Money (Missing Amount)",
            "tool": "deposit_money",
            "args": {"description": "Cash deposit"}
        },
        {
            "title": "💳 Pay Bill (Missing Payee)",
            "tool": "pay_bill",
            "args": {"amount": 2500, "due_date": "2024-11-30"}
        },
        {
            "title": "🔄 Setup Recurring Payment (Missing Details)",
            "tool": "setup_recurring_payment",
            "args": {"amount": 1500}
        },
        {
            "title": "📊 Set Spending Limit (Missing Category)",
            "tool": "set_spending_limit",
            "args": {"limit_amount": 8000}
        },
        {
            "title": "🎯 Create Savings Goal (Missing Name)",
            "tool": "create_savings_goal",
            "args": {"target_amount": 50000, "target_date": "2025-06-01"}
        },
        {
            "title": "📈 Get Available Categories (Complete)",
            "tool": "get_available_categories",
            "args": {}
        }
    ]

    for scenario in scenarios:
        print(f"\n{scenario['title']}")
        print("─" * 40)
        simulate_tool_call(agent, scenario['tool'], scenario['args'])

    print("\n🎉 Inquiry System Demo Complete!")
    print("\nℹ️  The inquiry system helps users by:")
    print("   • Identifying missing required arguments")
    print("   • Providing clear, helpful prompts")
    print("   • Showing available options (like categories)")
    print("   • Guiding users step-by-step through banking operations")

if __name__ == "__main__":
    main()