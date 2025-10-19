from django.shortcuts import render

from rest_framework.views import APIView
from rest_framework.decorators import api_view
# To return structured responses (e.g., JSON)
from rest_framework.response import Response

# To use standard HTTP status codes (like 200 OK, 400 BAD REQUEST)
from rest_framework import status


# views.py
import asyncio
import traceback
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from django.views.decorators.csrf import csrf_exempt
from rest_framework.response import Response
from rest_framework import status



# Import your agents
from .agent import (
    RouterAgent, 
    ProductAgent, 
    AccountAgent, 
    QAAgent, 
    PlannerAgent
)
from openai import OpenAI
import os
from .audio_utils import convert_audio_message
import wave

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
USER_MESSAGES = []


def wave_file( filename, pcm, channels=1, rate=24000, sample_width=2):
        with wave.open(filename, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(sample_width)
            wf.setframerate(rate)
            wf.writeframes(pcm)
            return wf

@api_view(['POST'])
@permission_classes([AllowAny])
def chat_message(request):
    """
    Main chat endpoint that uses the Router Agent to process messages.
    
    POST /api/chat/message/
    
    Request body:
    {
        "message": "I want to buy a house for 20 million tenge",
        "user_id": "1"  // optional, defaults to "1"
    }
    
    Response:
    {
        "success": true,
        "response": "Agent's response text",
        "agent_used": "Planner Agent",
        "user_id": "1"
    }
    """
    try:
        # Extract data from request
        user_message = request.data.get('message', '').strip()
        user_audio = request.data.get('audio', None)

        if user_audio is not None: 
            fname = f"{user_audio.name}.wav"
            audio_bytes = user_audio.read()   
            
            transcription = client.audio.transcriptions.create(
                model="gpt-4o-transcribe",
                file=(fname, audio_bytes)
            )
            print(transcription.text)
            user_message = transcription.text
        else: 
            print("Audio is none")
        # reset = request.data.get("reset")
        user_id = request.data.get('user_id', '1')
            
        # if reset: 
        #     USER_MESSAGES.clear()
        # Validate input

        
        # Append user_id to message if not already present
        # if 'user id' not in user_message.lower() and 'user_id' not in user_message.lower():
        #     user_message = f"{user_message}. My user id is {user_id}"
        
        print(f"\n📨 Received message: {user_message}")
        USER_MESSAGES.append(user_message)
        # Get the router agent
        agent_manager = AgentManager()
        router = agent_manager.get_router()
        
        # Process the request asynchronously
        try:
            response_text = asyncio.run(router.process_request(" ".join(USER_MESSAGES)))
        except RuntimeError as e:
            # If we're already in an event loop (edge case)
            if 'running event loop' in str(e):
                loop = asyncio.get_event_loop()
                response_text = loop.run_until_complete(router.process_request(user_message))
            else:
                raise
        
        print(f"✅ Response generated successfully")
        
        # Return successful response
        return Response({
            'success': True,
            'response': response_text,
            'agent_used': 'Router Agent',
            'user_id': user_id
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"❌ Error in chat_message: {e}")
        traceback.print_exc()
        
        return Response({
            'success': False,
            'error': str(e),
            'message': 'An error occurred while processing your request'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
class AgentManager:
    """
    Singleton class to manage agent instances.
    Ensures agents are created only once and reused across requests.
    """
    _instance = None
    _agents_initialized = False
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(AgentManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if not AgentManager._agents_initialized:
            print("🚀 Initializing agents...")
            try:
                self.product_agent = ProductAgent()
                print("✓ Product Agent initialized")
                
                self.account_agent = AccountAgent()
                print("✓ Account Agent initialized")
                
                self.qa_agent = QAAgent("./chat/Zamanbank_kb.txt")
                print("✓ QA Agent initialized")
                
                self.planner_agent = PlannerAgent()
                print("✓ Planner Agent initialized")
                
                # Create the router agent with all specialist agents
                self.router_agent = RouterAgent(agents=[
                    self.product_agent,
                    self.account_agent,
                    self.qa_agent,
                    self.planner_agent
                ])
                print("✓ Router Agent initialized")
                
                AgentManager._agents_initialized = True
                print("✅ All agents initialized successfully!")
                
            except Exception as e:
                print(f"❌ Error initializing agents: {e}")
                traceback.print_exc()
                raise
    
    def get_router(self):
        """Get the router agent instance"""
        return self.router_agent
    
    def get_agent(self, agent_type):
        """Get a specific agent by type"""
        agent_map = {
            'product': self.product_agent,
            'account': self.account_agent,
            'qa': self.qa_agent,
            'planner': self.planner_agent,
        }
        return agent_map.get(agent_type.lower())


@api_view(['POST'])
@permission_classes([AllowAny])
def direct_agent_message(request, agent_type):
    """
    Endpoint for directly calling a specific agent (bypassing router).
    Useful for testing individual agents.
    
    POST /api/chat/message/direct/<agent_type>/
    
    Available agent_types: 'planner', 'account', 'qa', 'product'
    
    Request body:
    {
        "message": "Your message here",
        "user_id": "1"
    }
    """
    try:
        # Extract data
        user_message = request.data.get('message', '').strip()
        user_id = request.data.get('user_id', '1')
        
        # Validate input
        if not user_message:
            return Response({
                'success': False,
                'error': 'Message field is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Append user_id if needed
        if 'user id' not in user_message.lower():
            user_message = f"{user_message}. My user id is {user_id}"
        
        print(f"\n📨 Direct message to {agent_type}: {user_message}")
        
        # Get agent manager and specific agent
        agent_manager = AgentManager()
        agent = agent_manager.get_agent(agent_type)
        
        if not agent:
            return Response({
                'success': False,
                'error': f'Unknown agent type: {agent_type}',
                'available_agents': ['product', 'account', 'qa', 'planner']
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Process request with specific agent
        response_text = asyncio.run(agent.process_request(user_message))
        
        print(f"✅ Response from {agent.name} generated successfully")
        
        return Response({
            'success': True,
            'response': response_text,
            'agent_used': agent.name,
            'user_id': user_id
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"❌ Error in direct_agent_message: {e}")
        traceback.print_exc()
        
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    """
    Health check endpoint to verify that agents are loaded and ready.
    
    GET /api/chat/health/
    
    Response:
    {
        "status": "healthy",
        "agents_initialized": true,
        "available_agents": ["Product Agent", "Account Agent", ...]
    }
    """
    try:
        agent_manager = AgentManager()
        
        return Response({
            'status': 'healthy',
            'agents_initialized': AgentManager._agents_initialized,
            'available_agents': [
                agent_manager.product_agent.name,
                agent_manager.account_agent.name,
                agent_manager.qa_agent.name,
                agent_manager.planner_agent.name,
            ],
            'message': 'All systems operational'
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        traceback.print_exc()
        
        return Response({
            'status': 'unhealthy',
            'error': str(e),
            'agents_initialized': AgentManager._agents_initialized
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def api_documentation(request):
    """
    API documentation endpoint.
    
    GET /api/chat/docs/
    """
    docs = {
        'title': 'Zaman Bank AI Agent API',
        'version': '1.0.0',
        'description': 'API for interacting with banking AI assistants',
        'endpoints': [
            {
                'path': '/api/chat/health/',
                'method': 'GET',
                'description': 'Check API health and agent status',
                'response_example': {
                    'status': 'healthy',
                    'agents_initialized': True,
                    'available_agents': ['Product Agent', 'Account Agent', 'QA agent', 'Planner Agent']
                }
            },
            {
                'path': '/api/chat/message/',
                'method': 'POST',
                'description': 'Send a message to the AI assistant (uses Router Agent)',
                'request_example': {
                    'message': 'I want to buy a house for 20 million tenge',
                    'user_id': '1'
                },
                'response_example': {
                    'success': True,
                    'response': 'Based on your financial status...',
                    'agent_used': 'Planner Agent',
                    'user_id': '1'
                }
            },
            {
                'path': '/api/chat/message/direct/<agent_type>/',
                'method': 'POST',
                'description': 'Send message directly to a specific agent',
                'agent_types': ['planner', 'account', 'qa', 'product'],
                'request_example': {
                    'message': 'What is my account balance?',
                    'user_id': '1'
                }
            }
        ],
        'example_requests': {
            'planner': 'I want to buy a house for 20 million tenge',
            'account': 'What is my account balance?',
            'qa': 'What are your bank working hours?',
            'product': 'What savings accounts do you offer?'
        }
    }
    
    return Response(docs, status=status.HTTP_200_OK)

@csrf_exempt
@api_view([ 'POST'])
@permission_classes([AllowAny])
def clear_thread(request): 
    if request.data.get('reset'): 
        USER_MESSAGES.clear()
    return Response({"reset":True}, status=status.HTTP_200_OK)

@api_view(['POST'])
@permission_classes([AllowAny])
def batch_messages(request):
    """
    Process multiple messages in a single request.
    
    POST /api/chat/batch/
    
    Request body:
    {
        "messages": [
            {"message": "What is my balance?", "user_id": "1"},
            {"message": "Show me savings products", "user_id": "1"}
        ]
    }
    
    Response:
    {
        "success": true,
        "results": [
            {"success": true, "response": "...", "agent_used": "..."},
            {"success": true, "response": "...", "agent_used": "..."}
        ]
    }
    """
    try:
        messages = request.data.get('messages', [])
        
        if not messages or not isinstance(messages, list):
            return Response({
                'success': False,
                'error': 'messages field must be a non-empty array'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if len(messages) > 10:
            return Response({
                'success': False,
                'error': 'Maximum 10 messages allowed per batch'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        agent_manager = AgentManager()
        router = agent_manager.get_router()
        
        results = []
        
        for msg_data in messages:
            try:
                user_message = msg_data.get('message', '').strip()
                user_id = msg_data.get('user_id', '1')
                
                if not user_message:
                    results.append({
                        'success': False,
                        'error': 'Empty message'
                    })
                    continue
                
                # Append user_id
                if 'user id' not in user_message.lower():
                    user_message = f"{user_message}. My user id is {user_id}"
                
                # Process message
                response_text = asyncio.run(router.process_request(user_message))
                
                results.append({
                    'success': True,
                    'response': response_text,
                    'agent_used': 'Router Agent',
                    'user_id': user_id
                })
                
            except Exception as e:
                results.append({
                    'success': False,
                    'error': str(e)
                })
        
        return Response({
            'success': True,
            'results': results,
            'total': len(messages),
            'successful': sum(1 for r in results if r.get('success'))
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        print(f"❌ Error in batch_messages: {e}")
        traceback.print_exc()
        
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)