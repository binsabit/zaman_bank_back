import json
import asyncio
import os
from dotenv import load_dotenv
from openai import OpenAI
from .functions import *
from .functions import (
    deposit_money, withdraw_money, get_account_statement,
    set_spending_limit, check_spending_against_budget,
    create_savings_goal, update_savings_goal_progress,
    get_available_categories
)

# Load environment variables from .env file
load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
class Agent():
    """
    A generic parent class for an agent that can use tools.
    Subclasses must:
    1. Call super().__init__() with their specific name, description, and tools.
    2. Override the _execute_tool() method to handle their specific functions.
    """
    def __init__(self, name: str, description: str, tools_json_path: str, system_prompt: str): 
        self.name = name
        self.description = description
        self.system_prompt = {
            "role": "system",
            "content": system_prompt
        }
        self.history = []
        try:
            with open(tools_json_path, 'r') as f: 
                self.tools = json.load(f)
        except FileNotFoundError:
            print(f"Warning: Tool file not found at {tools_json_path}. Agent will have no tools.")
            self.tools = []
        except json.JSONDecodeError:
            print(f"Warning: Could not decode JSON from {tools_json_path}. Agent will have no tools.")
            self.tools = []

    def _execute_tool(self, tool_name: str, args: dict, call_id: str, input_list: list) -> None:
        """
        Internal helper to execute tools. 
        Subclasses MUST override this method to implement their
        specific tool-handling logic.
        
        The subclass implementation is responsible for appending the
        'function_call_output' message to the input_list.
        """
        print(f"Error: Tool '{tool_name}' called, but _execute_tool() is not implemented in subclass.")
        
        # As a fallback, append an error message
        output_data = {"error": f"Tool '{tool_name}' not implemented by this agent."}
        input_list.append({
            "type": "function_call_output",
            "call_id": call_id,
            "output": json.dumps(output_data)
        })

    async def process_request(self, request: str) -> str:
        """
        The generic engine for processing a user request.
        1. Sends the request to the model.
        2. If the model requests function calls, executes them using _execute_tool.
        3. Sends the tool results back to the model for a final answer.
        """
        print(f"Processing request in {self.name}:", request)
        
        # input_list = [
        #     {"role": "user", "content": request}, 
        #     self.system_prompt,
        # ]
        self.history.append( {"role": "user", "content": request})
        self.history.append(self.system_prompt)
        # First API call (to get function call)
        # print("prompt", self.system_prompt)
        try:
            response = client.responses.create(
                model="gpt-5-nano",
                tools=self.tools,
                input=self.history,
            )
            self.history += response.output

            print("Planner agent\n", dir(response.output))
            # Loop through all function calls requested by the model
            for item in response.output:
                print("each item type:", item.type)
                if item.type == "function_call":
                    print("Function Call Detected:")
                    print(f"  Name: {item.name}")
                    
                    # Call the (overridden) helper method to execute the tool
                    self._execute_tool(
                        tool_name=item.name,
                        args=json.loads(item.arguments),
                        call_id=item.call_id,
                        input_list=self.history
                    )
                else:
                    print("item",item.content)
            # Second API call (to get the final text answer)
            final_response = client.responses.create(
                model="gpt-5-nano",
                tools=self.tools,
                input=self.history,
            )
            
            # Find and return the text response
            for item in final_response.output:
                if item.type == "message":
                    print(f"Final response: {final_response.output_text}")
                    return final_response.output_text
            print(final_response.output_text)
            return "Sorry, I couldn't find a text response."

        except Exception as e:
            print(f"An error occurred during processing: {e}")
            return "Sorry, I encountered an error while processing your request."



class RouterAgent:
    """
    A router agent that analyzes a user's request, asks an LLM
    to *choose* the correct agent, and then *invokes* that agent.
    
    This router does NOT use function calling for its own decision-making.
    """
    def __init__(self, agents: list):
        self.name = "Router Agent"
        self.agents_map = {} # Maps agent *names* (strings) to agent *objects*
        
        system_prompt_content = """
Вы - эксперт-маршрутизатор. Ваша задача - выбрать единственного лучшего специализированного агента для обработки запроса пользователя.
Вы должны отвечать ТОЛЬКО объектом JSON в формате: {"route_to": "AGENT_NAME"}

Вот доступные агенты и их описания:
"""
        # Build the map and the prompt content
        for agent in agents:
            # Use the agent's actual name (e.g., "Account Agent") as the key
            agent_name = agent.name
            self.agents_map[agent_name] = agent
            
            # Add this agent's info to the system prompt
            system_prompt_content += f'\n- AGENT_NAME: "{agent_name}"\n  Description: {agent.description}'

        system_prompt_content += "\n\nВыберите AGENT_NAME, который лучше всего подходит для запроса пользователя."
            
        self.system_prompt = {
            "role": "system",
            "content": system_prompt_content
        }

    async def process_request(self, request: str) -> str:
        """
        Routes the user's request to the appropriate specialist agent
        by asking an LLM to respond with JSON.
        """
        print(f"Processing request in {self.name}:", request)
        
        input_list = [
            self.system_prompt,
            {"role": "user", "content": request}
        ]

        try:
            # Make a single LLM call to decide which agent to use
            response = client.responses.create(
                model="gpt-5-nano",
                # NO 'tools' parameter here
                # response_format="json", # Force the model to output JSON
                input=input_list
            )

            # Get the JSON text from the model's response
            if not response.output and response.output[0].type != "text":
                raise Exception("Router LLM did not return a text response.")
            
            for item in response.output:
                if item.type == "message":
                    json_text = response.output_text
                    print(f"Router Decision: {json_text}")

                    # Parse the JSON to get the decision
                    decision = json.loads(json_text)
                    agent_name = decision.get("route_to")

                    # Find the corresponding agent object and invoke it
                    if agent_name in self.agents_map:
                        selected_agent = self.agents_map[agent_name]
                        print(f"Router: Invoking {selected_agent.name}...")
                        
                        # Here is the invocation:
                        return await selected_agent.process_request(request)
                    else:
                        print(f"Router: Could not find an agent named '{agent_name}'.")
                        return "Sorry, I am unable to route your request to the correct specialist."
                else: 
                    print(item)
                    
        except Exception as e:
            print(f"An error occurred in the router: {e}")
            # Fallback for JSON parsing errors or other issues
            return "Sorry, I encountered an error while routing your request."



class ProductAgent():
    def __init__ (self):
        self.name: str = "Product Agent"
        self.description: str = """
            Агент, который помогает пользователям с запросами о продуктах, рекомендациями и получением информации о различных продуктах.
            А также с пользовательскими продуктами и их деталями.
            Предоставляет помощь с созданием продуктов и рекомендациями на основе предпочтений и потребностей пользователя.

            ВСЕГДА ОТВЕЧАЙТЕ НА РУССКОМ ЯЗЫКЕ.
            """
        with open ("./chat/tools/tools_products.json", "r") as f:
            tools_data = json.load(f)
            self.tools = tools_data    

    async def process_request(self, request: str) -> str:
        print("Processing request in ProductAgent:", request)

        input_list = [
            {"role": "system", "content": "Вы - помощник по банковским продуктам. ВСЕГДА отвечайте на русском языке."},
            {"role": "user", "content": request}
        ]
        response = client.responses.create(
            model="gpt-5-nano",
            tools=self.tools,
            input=input_list,
        )
        input_list += response.output

        i = 0
        for item in response.output:
            if item.type == "function_call":
                print(i)
                print("Function Call Detected:")
                print("Name:", item.name)
            i+=1
        
        if len(response.output) > 0 and response.output[1].type == "function_call":
            print(response.output[1].name)

            item = response.output[1]
            print(item.name)
            data = self.execute_tool(
                tool_name=item.name,
                args= json.loads(item.arguments)
            )
            input_list.append({
                "type": "function_call_output",
                "call_id": item.call_id,
                "output": json.dumps({
                  "data": data
                })
            })
        response = client.responses.create(
            model="gpt-5-nano",
            tools=self.tools,
            input=input_list,
        )

        return response.output_text

    
    def execute_tool(self, tool_name: str,args: dict) -> dict:
        if tool_name == "get_bank_products":
            return self.get_bank_products()
        else:
            return {"error": f"Tool '{tool_name}' not found"}

    def get_bank_products(self):
        print("Fetching bank products...")
        with open ("./chat/tools/products_list.json", "r") as f:
            products = json.load(f)
        return {"products": products}

class AccountAgent():
    def __init__ (self):
        self.name: str = "Account Agent"
        self.description: str = """
            Вы - Единый Менеджер Счетов, безопасный, человекоподобный банковский помощник для Заман Банка.
            У вас есть доступ к комплексным банковским инструментам и вы можете помочь с:
            - Запросы баланса счета
            - Денежные переводы, депозиты и снятие средств
            - Оплата счетов и регулярные платежи
            - Выписки по счету и анализ расходов
            - Управление бюджетом и сберегательные цели

            ВАЖНОЕ ПОВЕДЕНИЕ:
            1. Когда функции инструментов возвращают ответ "inquiry", это означает, что отсутствует необходимая информация.
               Представьте сообщение запроса пользователю и дождитесь их ответа перед продолжением.
            2. Для переводов всегда спрашивайте подтверждение перед выполнением.
            3. Будьте полезны и помогайте пользователям шаг за шагом с любой недостающей информацией.
            4. ID счета пользователя всегда 1.
            5. Для переводов целевые счета выбираются случайно между ID 2-10, если не указано иное.

            При запросе подтверждения предлагайте четкие варианты: "Подтвердить" или "Отменить"

            ВСЕГДА ОТВЕЧАЙТЕ НА РУССКОМ ЯЗЫКЕ.
            """
        with open ("./chat/tools/tools_account.json", "r") as f:
            tools_data = json.load(f)
            self.tools = tools_data

        self.history = []
        # FIX 1: Create a single, persistent Repo instance for this agent
        self.repo = Repo()

    def _check_missing_args(self, tool_name: str, args: dict) -> tuple[bool, str]:
        """
        Check if required arguments are missing and return inquiry message if needed.
        Returns (has_missing_args, inquiry_message)
        """
        missing_args = []
        inquiry_message = ""

        if tool_name == "transfer_funds":
            if 'amount' not in args or args['amount'] is None:
                missing_args.append("amount")

        elif tool_name == "deposit_money":
            if 'amount' not in args or args['amount'] is None:
                missing_args.append("amount")

        elif tool_name == "withdraw_money":
            if 'amount' not in args or args['amount'] is None:
                missing_args.append("amount")

        elif tool_name == "pay_bill":
            if 'payee' not in args or not args['payee']:
                missing_args.append("payee")
            if 'amount' not in args or args['amount'] is None:
                missing_args.append("amount")
            if 'due_date' not in args or not args['due_date']:
                missing_args.append("due_date")

        elif tool_name == "setup_recurring_payment":
            if 'payee' not in args or not args['payee']:
                missing_args.append("payee")
            if 'amount' not in args or args['amount'] is None:
                missing_args.append("amount")
            if 'frequency' not in args or not args['frequency']:
                missing_args.append("frequency")

        elif tool_name == "set_spending_limit":
            if 'category_id' not in args or args['category_id'] is None:
                missing_args.append("category_id")
            if 'limit_amount' not in args or args['limit_amount'] is None:
                missing_args.append("limit_amount")

        elif tool_name == "check_spending_against_budget":
            if 'category_id' not in args or args['category_id'] is None:
                missing_args.append("category_id")

        elif tool_name == "create_savings_goal":
            if 'goal_name' not in args or not args['goal_name']:
                missing_args.append("goal_name")
            if 'target_amount' not in args or args['target_amount'] is None:
                missing_args.append("target_amount")

        elif tool_name == "update_savings_goal_progress":
            if 'goal_name' not in args or not args['goal_name']:
                missing_args.append("goal_name")
            if 'progress_amount' not in args or args['progress_amount'] is None:
                missing_args.append("progress_amount")

        if missing_args:
            # Create inquiry message based on missing arguments
            if tool_name == "transfer_funds":
                if "amount" in missing_args:
                    inquiry_message = "Мне нужно знать сумму перевода. Сколько вы хотите перевести (в тенге)?"

            elif tool_name == "deposit_money":
                if "amount" in missing_args:
                    inquiry_message = "Сколько вы хотите внести (в тенге)?"

            elif tool_name == "withdraw_money":
                if "amount" in missing_args:
                    inquiry_message = "Сколько вы хотите снять (в тенге)?"

            elif tool_name == "pay_bill":
                if "payee" in missing_args:
                    inquiry_message = "Кому вы хотите заплатить? Пожалуйста, укажите имя получателя."
                elif "amount" in missing_args:
                    inquiry_message = "Какая сумма счета (в тенге)?"
                elif "due_date" in missing_args:
                    inquiry_message = "Когда срок оплаты счета? Пожалуйста, укажите дату в формате (ГГГГ-ММ-ДД)."

            elif tool_name == "setup_recurring_payment":
                if "payee" in missing_args:
                    inquiry_message = "Кто должен получать регулярный платеж?"
                elif "amount" in missing_args:
                    inquiry_message = "Какая должна быть сумма регулярного платежа (в тенге)?"
                elif "frequency" in missing_args:
                    inquiry_message = "Как часто должен происходить этот платеж? Выберите из: ежедневно, еженедельно, раз в две недели, ежемесячно, ежеквартально."

            elif tool_name == "set_spending_limit":
                if "category_id" in missing_args:
                    categories = get_available_categories(self.repo)
                    cat_list = "\n".join([f"{cat_id}: {cat_desc}" for cat_id, cat_desc in categories.items()])
                    inquiry_message = f"Для какой категории расходов вы хотите установить лимит? Доступные категории:\n{cat_list}\n\nПожалуйста, укажите номер ID категории."
                elif "limit_amount" in missing_args:
                    inquiry_message = "Какой должен быть лимит расходов (в тенге)?"

            elif tool_name == "check_spending_against_budget":
                if "category_id" in missing_args:
                    categories = get_available_categories(self.repo)
                    cat_list = "\n".join([f"{cat_id}: {cat_desc}" for cat_id, cat_desc in categories.items()])
                    inquiry_message = f"Какую категорию вы хотите проверить по вашему бюджету? Доступные категории:\n{cat_list}\n\nПожалуйста, укажите номер ID категории."

            elif tool_name == "create_savings_goal":
                if "goal_name" in missing_args:
                    inquiry_message = "Как вы хотите назвать вашу цель накоплений?"
                elif "target_amount" in missing_args:
                    inquiry_message = "Какая ваша целевая сумма накоплений (в тенге)?"

            elif tool_name == "update_savings_goal_progress":
                if "goal_name" in missing_args:
                    inquiry_message = "Какую цель накоплений вы хотите обновить?"
                elif "progress_amount" in missing_args:
                    inquiry_message = "Какая ваша текущая сумма прогресса (в тенге)?"

            return True, inquiry_message

        return False, ""

    def _execute_tool(self, tool_name: str, args: dict, call_id: str, input_list: list) -> None:
        """
        Internal helper to execute tools and append results to the input list.
        """
        output_data = None

        # Check for missing arguments first
        has_missing, inquiry_msg = self._check_missing_args(tool_name, args)
        if has_missing:
            output_data = {
                "inquiry": True,
                "message": inquiry_msg,
                "tool_name": tool_name,
                "current_args": args
            }
            # Append the inquiry result
            input_list.append({
                "type": "function_call_output",
                "call_id": call_id,
                "output": json.dumps(output_data)
            })
            return

        try:
            if tool_name == "get_account_balance":
                account_id_int = int(args.get('account_id', 1))
                output = get_account_balance(account_id=account_id_int, repo=self.repo)
                output_data = {"balance": output}

            elif tool_name == "transfer_funds":
                amount = float(args['amount'])
                memo = args.get('memo', '')
                to_account_id = args.get('to_account_id', None)
                output = transfer_funds(repo=self.repo, amount=amount, memo=memo, to_account_id=to_account_id)
                output_data = {"result": output.__dict__}

            elif tool_name == "deposit_money":
                amount = float(args['amount'])
                description = args.get('description', 'Deposit')
                output = deposit_money(repo=self.repo, amount=amount, description=description)
                output_data = {"result": output.__dict__}

            elif tool_name == "withdraw_money":
                amount = float(args['amount'])
                description = args.get('description', 'Withdrawal')
                output = withdraw_money(repo=self.repo, amount=amount, description=description)
                output_data = {"result": output.__dict__}

            elif tool_name == "get_account_statement":
                days = int(args.get('days', 30))
                output = get_account_statement(repo=self.repo, days=days)
                output_data = {"statement": output}

            elif tool_name == "pay_bill":
                payee = args['payee']
                amount = float(args['amount'])
                due_date = args['due_date']
                output = pay_bill(repo=self.repo, account_id=1, payee=payee, amount=amount, due_date=due_date)
                output_data = {"result": output.__dict__}

            elif tool_name == "setup_recurring_payment":
                payee = args['payee']
                amount = float(args['amount'])
                frequency = args['frequency']
                output = setup_recurring_payment(repo=self.repo, account_id=1, payee=payee, amount=amount, frequency=frequency)
                output_data = {"success": output}

            elif tool_name == "analyze_spending":
                period = args.get('period', '30d')
                output = analyze_spending(repo=self.repo, account_id=1, period=period)
                output_data = {"analysis": output.__dict__}

            elif tool_name == "check_account_health":
                days = int(args.get('days', 90))
                output = check_account_health(repo=self.repo, account_id=1, days=days)
                output_data = {"health": output.__dict__}

            elif tool_name == "set_spending_limit":
                category_id = int(args['category_id'])
                limit_amount = float(args['limit_amount'])
                period = args.get('period', 'monthly')
                output = set_spending_limit(repo=self.repo, category_id=category_id, limit_amount=limit_amount, period=period)
                output_data = {"success": output}

            elif tool_name == "check_spending_against_budget":
                category_id = int(args['category_id'])
                output = check_spending_against_budget(repo=self.repo, category_id=category_id)
                output_data = {"budget_check": output}

            elif tool_name == "create_savings_goal":
                goal_name = args['goal_name']
                target_amount = float(args['target_amount'])
                target_date = args.get('target_date', '')
                output = create_savings_goal(repo=self.repo, goal_name=goal_name, target_amount=target_amount, target_date=target_date)
                output_data = {"success": output}

            elif tool_name == "update_savings_goal_progress":
                goal_name = args['goal_name']
                progress_amount = float(args['progress_amount'])
                output = update_savings_goal_progress(repo=self.repo, goal_name=goal_name, progress_amount=progress_amount)
                output_data = {"success": output}

            elif tool_name == "get_available_categories":
                output = get_available_categories(repo=self.repo)
                output_data = {"categories": output}

            else:
                output_data = {"error": f"Tool '{tool_name}' not found"}

        except KeyError as e:
            output_data = {"error": f"Missing required argument: {str(e)}"}
        except ValueError as e:
            output_data = {"error": f"Invalid argument format: {str(e)}"}
        except Exception as e:
            output_data = {"error": f"Execution error: {str(e)}"}

        # Append the tool's result to the list for the next API call
        input_list.append({
            "type": "function_call_output",
            "call_id": call_id,
            "output": json.dumps(output_data)
        })

    async def process_request(self, request: str) -> str:
        print("Processing request in AccountAgent:", request)

        # Add system message to ensure Russian responses
        if not any(msg.get("role") == "system" for msg in self.history):
            self.history.append({
                "role": "system",
                "content": "Вы - банковский помощник Заман Банка. ВСЕГДА отвечайте на русском языке. Будьте вежливы и профессиональны."
            })

        self.history.append({"role": "user", "content": request})
        
        # First API call (to get function call)
        response = client.responses.create(
            model="gpt-5-nano",
            tools=self.tools,
            input=self.history,
        )
        # input_list += response.output
        self.history += response.output

        # Loop through all function calls requested by the model
        for item in response.output:
            if item.type == "function_call":
                print("Function Call Detected:")
                print(f"  Name: {item.name}")
                
                # FIX 4: Call the new helper method to execute the tool
                self._execute_tool(
                    tool_name=item.name,
                    args=json.loads(item.arguments),
                    call_id=item.call_id,
                    input_list=self.history
                )
        
        # Second API call (to get the final text answer)
        final_response = client.responses.create(
            model="gpt-5-nano",
            tools=self.tools,
            input=self.history,
        )
        # self.history.extend(input_list)
        # FIX 5: Return the actual text response, not 'input_list.output_text'
        print(final_response.output_text)
        
        return final_response.output_text


class QAAgent:
    """
    A simple Q&A agent that answers general knowledge questions.
    It inherits from the parent Agent class and provides its
    own implementation of _execute_tool.
    """
    def __init__(self, knowledge_base):
        # Call the parent's __init__ with this agent's specific info
        file =  client.files.create(
            file=open(knowledge_base, "rb"),
            purpose='assistants'
        )
        vector_store = client.vector_stores.create(
            name="Support FAQ"
        )
        client.vector_stores.files.create(
            vector_store_id=vector_store.id,
            file_id=file.id
            )
        self.vector_store_id = vector_store.id
        self.name = "QA agent"
        self.description = "Этот агент отвечает на общие вопросы о продуктах и услугах, предоставляемых банком, и отвечает на часто задаваемые вопросы из базы знаний. ВСЕГДА ОТВЕЧАЕТ НА РУССКОМ ЯЗЫКЕ."
        # This agent doesn't need extra state like self.repo

    async def process_request(self, request: str) -> str:
        print("Processing request in Q&A agent:", request)

        input_list = [
            {"role": "system", "content": "Вы - банковский помощник службы поддержки. ВСЕГДА отвечайте на русском языке, используя информацию из базы знаний."},
            {"role": "user", "content": request}
        ]
        
        # First API call (to get function call)
        response = client.responses.create(
            model="gpt-5-nano",
            input=input_list,
            tools=[{
                "type": "file_search",
                "vector_store_ids": [self.vector_store_id]
            }], 
            include=["file_search_call.results"]
        )
        input_list += response.output

        # Loop through all function calls requested by the model
        for item in response.output:
            if item.type == "message": 
                print(response.output_text)
                return response.output_text
                
        
        # # Second API call (to get the final text answer)
        # final_response = client.responses.create(
        #     model="gpt-5-nano",
        #     tools=self.tools,
        #     input=input_list,
        # )
        
        # FIX 5: Return the actual text response, not 'input_list.output_text'
        # print(final_response.output_text)
        
        # return "Sorry, I encountered an issue processing your request."

class PlannerAgent(Agent):
    """
    An agent that helps users create financial plans to achieve their goals.
    It first assesses the user's financial status and then builds a
    step-by-step plan.
    """
    def __init__(self):
        # The repo holds the financial data (debts, savings, etc.)
        trs = [
        Transaction(transaction_id="tx_salary_oct", date="2025-10-05T10:00:00Z", description="Monthly Salary", amount=450000, category_id=1, account_to_id=1, account_from_id=10),
        Transaction(transaction_id="tx_rent_oct", date="2025-10-06T12:00:00Z", description="Rent Payment", amount=-150000, category_id=2, account_to_id=1, account_from_id=11),
        Transaction(transaction_id="tx_grocery_1", date="2025-10-07T09:00:00Z", description="Supermarket Groceries", amount=-25000, category_id=3, account_to_id=1, account_from_id=12),
        Transaction(transaction_id="tx_utility_oct", date="2025-10-15T11:00:00Z", description="Utilities Bill", amount=-12000, category_id=2, account_to_id=1, account_from_id=13),
        Transaction(transaction_id="tx_grocery_2", date="2025-10-16T18:30:00Z", description="Groceries", amount=-18000, category_id=3, account_to_id=1, account_from_id=14),
        Transaction(transaction_id="tx_coffee_1", date="2025-10-14T15:00:00Z", description="Coffee Shop", amount=-1200, category_id=4, account_to_id=1, account_from_id=15),
        Transaction(transaction_id="tx_online_1", date="2025-10-17T20:00:00Z", description="Online Store Purchase", amount=-950, category_id=5, account_to_id=1, account_from_id=16),
        Transaction(transaction_id="tx_coffee_2", date="2025-10-18T09:15:00Z", description="Morning Coffee", amount=-500, category_id=4, account_to_id=1, account_from_id=17)]
        self.repo = Repo()
        self.repo.transactions = trs
        self.repo.debts = {1:-5050}
        self.history = []
        try:
            with open("tools_planner.json", 'r') as f: 
                self.tools = json.load(f)
        except FileNotFoundError:
            print(f"Warning: Tool file not found. Agent will have no tools.")
            self.tools = []

        super().__init__(
            name="Planner Agent",
            description="Используйте этого агента, когда пользователь просит помощи с финансовым планом или целью, например, накоплением на машину, дом или отпуск.",
            tools_json_path="tools_planner.json",
            system_prompt =
f"""
Вы - эксперт по финансовому планированию в Заман Банке. Пользователь хочет достичь финансовой цели.
Сначала вы должны вызвать функцию `get_financial_status`, чтобы получить представление о финансовом состоянии пользователя.
На основе этой информации предоставьте пошаговый план менее чем в 200 словах.

ВСЕГДА ОТВЕЧАЙТЕ НА РУССКОМ ЯЗЫКЕ.
"""
        )
    
    def _execute_tool(self, tool_name: str, args: dict, call_id: str, input_list: list) -> None:
        """
        Overrides the parent method to handle the planner's specific tools.
        Correctly constructs the follow-up message with the tool output.
        """
        output_data = None
        if tool_name == "get_financial_status":
            print("Finanncial stats")
            try:
                # ... (Existing logic for calling get_financial_status)
                user_id_str = args.get("user_id")
                if not user_id_str:
                    raise ValueError("user_id is required.")
                
                account_id_int = int(user_id_str)
                output_data = get_financial_status(account_id=account_id_int, repo=self.repo)
                print("Output data is sent,", output_data)
            except (ValueError, KeyError) as e:
                output_data = {"error": f"Invalid input: {str(e)}"}
            except Exception as e:
                output_data = {"error": f"An unexpected error occurred: {str(e)}"}
        else:
            output_data = {"error": f"Tool '{tool_name}' is not recognized by PlannerAgent."}
            
        # --- START OF CORRECTION ---

        # 1. Append the Tool Response (Role: 'tool')
        # This message provides the output of the function call identified by call_id.

        input_list.append({
            "type": "function_call_output",
            "call_id": call_id,
            "output": json.dumps(output_data)
        })
        
        # 2. Append a NEW User Message (The final instruction for planning)
        # The agent now has the financial data via the tool message. 
        # The new user message can be a direct instruction to synthesize and plan.
        
        # Get the original user request from the history to re-state the goal
        # original_request = next((item['content'] for item in input_list if item['role'] == 'user'), "")