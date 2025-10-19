from django.urls import path
from .views import *

# Defines the URL patterns for the chat application.
urlpatterns = [
    # Main chat endpoint (uses Router Agent) - support both with and without trailing slash
    path('message', chat_message, name='chat-message'),
    path('message/', chat_message, name='chat-message-slash'),
    path('reset', clear_thread, name='clear'),
    path('reset/', clear_thread, name='clear-slash'),
    # Direct agent access (for testing specific agents)
    path('message/direct/<str:agent_type>', direct_agent_message, name='direct-agent'),
    path('message/direct/<str:agent_type>/', direct_agent_message, name='direct-agent-slash'),

    # Batch processing
    path('batch', batch_messages, name='batch-messages'),
    path('batch/', batch_messages, name='batch-messages-slash'),

    # Health check
    path('health', health_check, name='health-check'),
    path('health/', health_check, name='health-check-slash'),

    # API documentation
    path('docs', api_documentation, name='api-docs'),
    path('docs/', api_documentation, name='api-docs-slash'),
]
