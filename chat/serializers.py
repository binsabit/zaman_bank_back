# serializers.py (optional but recommended for DRF)
from rest_framework import serializers


class ChatMessageSerializer(serializers.Serializer):
    """Serializer for incoming chat messages"""
    message = serializers.CharField(
        required=True,
        allow_blank=False,
        max_length=5000,
        help_text="The user's message to the AI assistant"
    )
    user_id = serializers.CharField(
        required=False,
        default='1',
        max_length=50,
        help_text="The user's ID (defaults to '1')"
    )
    
    def validate_message(self, value):
        """Validate that message is not just whitespace"""
        if not value.strip():
            raise serializers.ValidationError("Message cannot be empty or whitespace only")
        return value.strip()


class ChatResponseSerializer(serializers.Serializer):
    """Serializer for chat responses"""
    success = serializers.BooleanField()
    response = serializers.CharField(required=False)
    agent_used = serializers.CharField(required=False)
    user_id = serializers.CharField(required=False)
    error = serializers.CharField(required=False)
    message = serializers.CharField(required=False)


class BatchMessageItemSerializer(serializers.Serializer):
    """Serializer for a single message in a batch request"""
    message = serializers.CharField(required=True, max_length=5000)
    user_id = serializers.CharField(required=False, default='1', max_length=50)


class BatchMessagesSerializer(serializers.Serializer):
    """Serializer for batch message requests"""
    messages = BatchMessageItemSerializer(many=True, required=True)
    
    def validate_messages(self, value):
        """Validate messages array"""
        if not value:
            raise serializers.ValidationError("Messages array cannot be empty")
        if len(value) > 10:
            raise serializers.ValidationError("Maximum 10 messages allowed per batch")
        return value


class HealthCheckResponseSerializer(serializers.Serializer):
    """Serializer for health check responses"""
    status = serializers.CharField()
    agents_initialized = serializers.BooleanField()
    available_agents = serializers.ListField(child=serializers.CharField())
    message = serializers.CharField(required=False)
    error = serializers.CharField(required=False)