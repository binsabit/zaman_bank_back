"""
Message handler for chat system with audio file processing.
Handles incoming messages including audio files and converts them to WAV format.
"""

import os
import tempfile
import logging
from pathlib import Path
from typing import Dict, Any, Optional, List, Union
import mimetypes
import base64

from .audio_utils import convert_audio_message, AudioConverter

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChatMessageHandler:
    """
    Handles incoming chat messages including audio file processing.
    Converts audio files to WAV format for further processing.
    """

    def __init__(self, audio_output_dir: Optional[str] = None):
        """
        Initialize the message handler.

        Args:
            audio_output_dir: Directory to store converted audio files
        """
        self.audio_output_dir = audio_output_dir or tempfile.mkdtemp(prefix="chat_audio_")
        os.makedirs(self.audio_output_dir, exist_ok=True)

        # Supported audio MIME types
        self.audio_mime_types = {
            'audio/mpeg',       # MP3
            'audio/mp4',        # M4A
            'audio/aac',        # AAC
            'audio/ogg',        # OGG
            'audio/flac',       # FLAC
            'audio/wav',        # WAV
            'audio/x-wav',      # WAV (alternative)
            'audio/webm',       # WebM
            'audio/3gpp',       # 3GP
            'audio/amr',        # AMR
            'audio/opus',       # Opus
        }

        logger.info(f"ChatMessageHandler initialized with audio directory: {self.audio_output_dir}")

    def process_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """
        Process an incoming chat message, handling audio files.

        Args:
            message: Message dictionary containing text, attachments, etc.

        Returns:
            Processed message with converted audio files
        """
        try:
            processed_message = message.copy()

            # Handle different message formats
            if 'attachments' in message:
                processed_message['attachments'] = self._process_attachments(message['attachments'])

            if 'files' in message:
                processed_message['files'] = self._process_files(message['files'])

            # Handle inline audio data
            if 'audio_data' in message:
                processed_message = self._process_inline_audio(processed_message)

            return processed_message

        except Exception as e:
            logger.error(f"Error processing message: {e}")
            return message  # Return original message if processing fails

    def _process_attachments(self, attachments: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process message attachments, converting audio files."""
        processed_attachments = []

        for attachment in attachments:
            try:
                # Check if attachment is an audio file
                if self._is_audio_attachment(attachment):
                    converted_attachment = self._convert_audio_attachment(attachment)
                    processed_attachments.append(converted_attachment)
                else:
                    processed_attachments.append(attachment)

            except Exception as e:
                logger.error(f"Error processing attachment: {e}")
                processed_attachments.append(attachment)  # Keep original if conversion fails

        return processed_attachments

    def _process_files(self, files: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process message files, converting audio files."""
        processed_files = []

        for file_info in files:
            try:
                if self._is_audio_file(file_info):
                    converted_file = self._convert_audio_file(file_info)
                    processed_files.append(converted_file)
                else:
                    processed_files.append(file_info)

            except Exception as e:
                logger.error(f"Error processing file: {e}")
                processed_files.append(file_info)

        return processed_files

    def _process_inline_audio(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Process inline audio data in the message."""
        try:
            audio_data = message['audio_data']

            # Handle base64 encoded audio
            if isinstance(audio_data, str) and audio_data.startswith('data:audio'):
                audio_bytes = self._decode_base64_audio(audio_data)
            elif isinstance(audio_data, bytes):
                audio_bytes = audio_data
            else:
                logger.warning("Unknown audio data format")
                return message

            # Convert to WAV
            success, wav_path, error = convert_audio_message(audio_bytes, self.audio_output_dir)

            if success:
                message['converted_audio'] = {
                    'path': wav_path,
                    'format': 'wav',
                    'original_data': audio_data
                }
                logger.info(f"Converted inline audio to: {wav_path}")
            else:
                logger.error(f"Failed to convert inline audio: {error}")

        except Exception as e:
            logger.error(f"Error processing inline audio: {e}")

        return message

    def _is_audio_attachment(self, attachment: Dict[str, Any]) -> bool:
        """Check if attachment is an audio file."""
        # Check MIME type
        mime_type = attachment.get('content_type') or attachment.get('mime_type')
        if mime_type in self.audio_mime_types:
            return True

        # Check file extension
        filename = attachment.get('filename') or attachment.get('name', '')
        if filename:
            _, ext = os.path.splitext(filename.lower())
            audio_extensions = {'.mp3', '.m4a', '.aac', '.ogg', '.flac', '.wav', '.opus', '.webm', '.3gp', '.amr'}
            return ext in audio_extensions

        return False

    def _is_audio_file(self, file_info: Dict[str, Any]) -> bool:
        """Check if file is an audio file."""
        return self._is_audio_attachment(file_info)

    def _convert_audio_attachment(self, attachment: Dict[str, Any]) -> Dict[str, Any]:
        """Convert an audio attachment to WAV format."""
        try:
            # Get file data
            file_data = self._get_attachment_data(attachment)
            if not file_data:
                return attachment

            # Convert to WAV
            success, wav_path, error = convert_audio_message(file_data, self.audio_output_dir)

            if success:
                # Update attachment info
                converted_attachment = attachment.copy()
                converted_attachment['original_path'] = attachment.get('path')
                converted_attachment['path'] = wav_path
                converted_attachment['content_type'] = 'audio/wav'
                converted_attachment['mime_type'] = 'audio/wav'

                # Update filename
                original_filename = attachment.get('filename', 'audio')
                base_name = os.path.splitext(original_filename)[0]
                converted_attachment['filename'] = f"{base_name}.wav"

                # Add conversion info
                converted_attachment['conversion_info'] = {
                    'original_format': attachment.get('content_type'),
                    'converted_format': 'audio/wav',
                    'converter': 'AudioConverter'
                }

                logger.info(f"Converted attachment {original_filename} to WAV")
                return converted_attachment

            else:
                logger.error(f"Failed to convert attachment: {error}")
                return attachment

        except Exception as e:
            logger.error(f"Error converting audio attachment: {e}")
            return attachment

    def _convert_audio_file(self, file_info: Dict[str, Any]) -> Dict[str, Any]:
        """Convert an audio file to WAV format."""
        return self._convert_audio_attachment(file_info)  # Same logic

    def _get_attachment_data(self, attachment: Dict[str, Any]) -> Optional[bytes]:
        """Get the binary data from an attachment."""
        try:
            # Method 1: Direct file path
            if 'path' in attachment:
                with open(attachment['path'], 'rb') as f:
                    return f.read()

            # Method 2: Base64 encoded data
            if 'data' in attachment:
                data = attachment['data']
                if isinstance(data, str):
                    # Handle data URLs
                    if data.startswith('data:'):
                        return self._decode_base64_audio(data)
                    else:
                        return base64.b64decode(data)
                elif isinstance(data, bytes):
                    return data

            # Method 3: URL download (simplified)
            if 'url' in attachment:
                logger.warning("URL download not implemented")
                return None

            return None

        except Exception as e:
            logger.error(f"Error getting attachment data: {e}")
            return None

    def _decode_base64_audio(self, data_url: str) -> bytes:
        """Decode base64 audio data from data URL."""
        try:
            # Format: data:audio/mpeg;base64,<base64-data>
            if ';base64,' in data_url:
                base64_data = data_url.split(';base64,')[1]
                return base64.b64decode(base64_data)
            else:
                # Assume it's just base64 data
                return base64.b64decode(data_url)

        except Exception as e:
            logger.error(f"Error decoding base64 audio: {e}")
            raise

    def get_converted_audio_files(self) -> List[str]:
        """Get list of converted audio files."""
        try:
            wav_files = []
            for file in os.listdir(self.audio_output_dir):
                if file.endswith('.wav'):
                    wav_files.append(os.path.join(self.audio_output_dir, file))
            return wav_files
        except Exception as e:
            logger.error(f"Error listing converted files: {e}")
            return []

    def cleanup(self):
        """Clean up temporary files."""
        try:
            import shutil
            shutil.rmtree(self.audio_output_dir, ignore_errors=True)
            logger.info(f"Cleaned up audio directory: {self.audio_output_dir}")
        except Exception as e:
            logger.warning(f"Failed to cleanup audio directory: {e}")


# Example usage
def example_usage():
    """Example of how to use the ChatMessageHandler."""

    print("🎵 Chat Message Handler Example")
    print("=" * 40)

    handler = ChatMessageHandler()

    # Example message with audio attachment
    message_with_audio = {
        "text": "Here's a voice message",
        "user_id": "user123",
        "timestamp": "2024-10-19T10:00:00Z",
        "attachments": [
            {
                "filename": "voice_message.m4a",
                "content_type": "audio/mp4",
                "path": "/path/to/voice_message.m4a",
                "size": 1024000
            }
        ]
    }

    # Example message with inline audio data
    message_with_inline_audio = {
        "text": "Voice command",
        "user_id": "user456",
        "timestamp": "2024-10-19T10:05:00Z",
        "audio_data": "data:audio/mpeg;base64,<base64-encoded-mp3-data>"
    }

    # Process messages
    print("Processing message with audio attachment...")
    processed_msg1 = handler.process_message(message_with_audio)
    print(f"Processed attachments: {len(processed_msg1.get('attachments', []))}")

    print("\nProcessing message with inline audio...")
    processed_msg2 = handler.process_message(message_with_inline_audio)
    if 'converted_audio' in processed_msg2:
        print(f"Converted audio path: {processed_msg2['converted_audio']['path']}")

    # List converted files
    converted_files = handler.get_converted_audio_files()
    print(f"\nConverted audio files: {len(converted_files)}")

    # Cleanup
    handler.cleanup()


if __name__ == "__main__":
    example_usage()