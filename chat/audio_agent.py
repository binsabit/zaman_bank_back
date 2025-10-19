"""
Audio-enabled agent for handling voice messages in the banking system.
Integrates audio conversion and speech processing with existing banking agents.
"""

import asyncio
import json
import os
import logging
from typing import Dict, Any, Optional, Union
from pathlib import Path

from .agent import AccountAgent, RouterAgent, QAAgent, PlannerAgent
from .message_handler import ChatMessageHandler
from .audio_utils import AudioConverter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioEnabledAgent:
    """
    Wrapper agent that adds audio processing capabilities to existing banking agents.
    Handles voice messages by converting them to text and processing through appropriate agents.
    """

    def __init__(self, audio_output_dir: Optional[str] = None):
        """
        Initialize the audio-enabled agent.

        Args:
            audio_output_dir: Directory for storing converted audio files
        """
        self.message_handler = ChatMessageHandler(audio_output_dir)

        # Initialize banking agents
        self.account_agent = AccountAgent()
        self.qa_agent = QAAgent("Zamanbank_kb.txt")
        self.planner_agent = PlannerAgent()

        # Router agent for determining which agent to use
        self.router_agent = RouterAgent([
            self.account_agent,
            self.qa_agent,
            self.planner_agent
        ])

        logger.info("AudioEnabledAgent initialized with all banking agents")

    async def process_message_with_audio(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process a message that may contain audio files.

        Args:
            message: Message dictionary with text, audio files, etc.

        Returns:
            Response dictionary with agent response and processing info
        """
        try:
            # Step 1: Process audio files
            processed_message = self.message_handler.process_message(message)

            # Step 2: Extract text from the message
            text_content = self._extract_text_content(processed_message)

            if not text_content:
                return {
                    "success": False,
                    "error": "No text content found in message",
                    "processed_message": processed_message
                }

            # Step 3: Process through appropriate banking agent
            agent_response = await self.router_agent.process_request(text_content)

            # Step 4: Prepare response
            response = {
                "success": True,
                "agent_response": agent_response,
                "text_content": text_content,
                "processed_message": processed_message,
                "audio_files_processed": len(self._get_audio_files(processed_message))
            }

            return response

        except Exception as e:
            logger.error(f"Error processing message with audio: {e}")
            return {
                "success": False,
                "error": str(e),
                "processed_message": message
            }

    def _extract_text_content(self, message: Dict[str, Any]) -> str:
        """
        Extract text content from processed message.

        In a real implementation, this would include speech-to-text conversion
        for audio files. For now, it returns the text field.
        """
        text_parts = []

        # Get direct text
        if 'text' in message and message['text']:
            text_parts.append(message['text'])

        # Get transcribed audio (placeholder for speech-to-text)
        if 'converted_audio' in message:
            # This is where you would integrate speech-to-text
            audio_text = self._transcribe_audio(message['converted_audio']['path'])
            if audio_text:
                text_parts.append(audio_text)

        # Process attachments with converted audio
        if 'attachments' in message:
            for attachment in message['attachments']:
                if attachment.get('content_type') == 'audio/wav':
                    audio_text = self._transcribe_audio(attachment['path'])
                    if audio_text:
                        text_parts.append(audio_text)

        return " ".join(text_parts).strip()

    def _transcribe_audio(self, audio_path: str) -> Optional[str]:
        """
        Transcribe audio file to text using speech-to-text.

        This is a placeholder implementation. In a real system, you would:
        1. Use OpenAI Whisper API
        2. Use Google Speech-to-Text
        3. Use Azure Speech Services
        4. Use other speech recognition services
        """
        try:
            # Placeholder: Return a sample transcription
            # In reality, this would call a speech-to-text service

            logger.info(f"Transcribing audio file: {audio_path}")

            # Example using OpenAI Whisper (requires openai library)
            return self._transcribe_with_whisper(audio_path)

        except Exception as e:
            logger.error(f"Error transcribing audio: {e}")
            return None

    def _transcribe_with_whisper(self, audio_path: str) -> Optional[str]:
        """
        Transcribe audio using OpenAI Whisper API.
        """
        try:
            from openai import OpenAI

            # Use the same client from agent.py
            from .agent import client

            # Open audio file
            with open(audio_path, 'rb') as audio_file:
                # Call Whisper API
                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language="en"  # Can be auto-detected
                )

                return transcript.text

        except ImportError:
            logger.warning("OpenAI library not available for speech transcription")
            return None
        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            return None

    def _get_audio_files(self, message: Dict[str, Any]) -> list:
        """Get list of audio files in the message."""
        audio_files = []

        # Check converted audio
        if 'converted_audio' in message:
            audio_files.append(message['converted_audio']['path'])

        # Check attachments
        if 'attachments' in message:
            for attachment in message['attachments']:
                if attachment.get('content_type', '').startswith('audio/'):
                    audio_files.append(attachment.get('path'))

        return audio_files

    async def process_voice_command(self, audio_file_path: str) -> Dict[str, Any]:
        """
        Process a voice command from an audio file.

        Args:
            audio_file_path: Path to the audio file

        Returns:
            Response dictionary with transcription and agent response
        """
        try:
            # Create a message with the audio file
            message = {
                "text": "",
                "attachments": [{
                    "filename": os.path.basename(audio_file_path),
                    "content_type": self._get_audio_mime_type(audio_file_path),
                    "path": audio_file_path
                }]
            }

            # Process the message
            response = await self.process_message_with_audio(message)
            return response

        except Exception as e:
            logger.error(f"Error processing voice command: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _get_audio_mime_type(self, file_path: str) -> str:
        """Get MIME type for audio file."""
        import mimetypes
        mime_type, _ = mimetypes.guess_type(file_path)
        return mime_type or 'audio/wav'

    def cleanup(self):
        """Clean up resources."""
        self.message_handler.cleanup()


# Voice Banking Assistant - Main interface
class VoiceBankingAssistant:
    """
    Main interface for voice-enabled banking assistant.
    Combines audio processing with banking operations.
    """

    def __init__(self):
        self.audio_agent = AudioEnabledAgent()
        logger.info("Voice Banking Assistant initialized")

    async def handle_voice_message(self, audio_input: Union[str, bytes, Dict[str, Any]]) -> str:
        """
        Handle a voice message and return a text response.

        Args:
            audio_input: Audio file path, bytes, or message dict

        Returns:
            Text response from the banking system
        """
        try:
            # Convert different input types to message format
            if isinstance(audio_input, str):
                # File path
                message = {
                    "text": "",
                    "attachments": [{
                        "filename": os.path.basename(audio_input),
                        "content_type": self.audio_agent._get_audio_mime_type(audio_input),
                        "path": audio_input
                    }]
                }
            elif isinstance(audio_input, bytes):
                # Raw audio bytes
                message = {
                    "text": "",
                    "audio_data": audio_input
                }
            elif isinstance(audio_input, dict):
                # Already formatted message
                message = audio_input
            else:
                return "Unsupported audio input format"

            # Process the voice message
            response = await self.audio_agent.process_message_with_audio(message)

            if response["success"]:
                return response["agent_response"]
            else:
                return f"Error processing voice message: {response.get('error', 'Unknown error')}"

        except Exception as e:
            logger.error(f"Error handling voice message: {e}")
            return f"Sorry, I encountered an error processing your voice message: {str(e)}"

    async def handle_text_with_audio(self, text: str, audio_file: Optional[str] = None) -> str:
        """
        Handle a message with both text and optional audio.

        Args:
            text: Text content
            audio_file: Optional audio file path

        Returns:
            Text response from the banking system
        """
        message = {"text": text}

        if audio_file and os.path.exists(audio_file):
            message["attachments"] = [{
                "filename": os.path.basename(audio_file),
                "content_type": self.audio_agent._get_audio_mime_type(audio_file),
                "path": audio_file
            }]

        return await self.handle_voice_message(message)

    def cleanup(self):
        """Clean up resources."""
        self.audio_agent.cleanup()


# Example usage and testing
async def example_usage():
    """Example of how to use the voice banking assistant."""
    print("🎤 Voice Banking Assistant Example")
    print("=" * 50)

    assistant = VoiceBankingAssistant()

    # Example 1: Text-only message
    print("\n1. Text-only banking query:")
    response = await assistant.handle_text_with_audio("What is my account balance?")
    print(f"Response: {response}")

    # Example 2: Voice message (if audio file exists)
    audio_file = "voice_command.wav"
    if os.path.exists(audio_file):
        print(f"\n2. Voice message from {audio_file}:")
        response = await assistant.handle_voice_message(audio_file)
        print(f"Response: {response}")
    else:
        print(f"\n2. Audio file {audio_file} not found - skipping voice test")

    # Example 3: Combined text and audio
    print("\n3. Combined text and audio message:")
    response = await assistant.handle_text_with_audio(
        "I want to transfer money",
        audio_file if os.path.exists(audio_file) else None
    )
    print(f"Response: {response}")

    assistant.cleanup()
    print("\n✅ Voice banking assistant demo completed!")


if __name__ == "__main__":
    asyncio.run(example_usage())