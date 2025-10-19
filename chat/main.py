from agent import * 

user_request = "I want to buy a house for 20mln tenge. My user id is 1"

product_agent = ProductAgent()
account_agent = AccountAgent()
qa_agent = QAAgent("Zamanbank_kb.txt")
planner_agent = PlannerAgent()
# agent = RouterAgent(agents=[product_agent, account_agent])
import asyncio
asyncio.run(planner_agent.process_request(user_request))