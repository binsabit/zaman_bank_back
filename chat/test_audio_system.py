#!/usr/bin/env python3
"""
Comprehensive test suite for the audio conversion system.
Tests audio file handling, conversion, and integration with banking agents.
"""

import asyncio
import os
import tempfile
import wave
import numpy as np
from pathlib import Path

# Test imports (with graceful fallbacks)
try:
    from audio_utils import AudioConverter, convert_audio_message
    from message_handler import ChatMessageHandler
    from audio_agent import VoiceBankingAssistant
    IMPORTS_AVAILABLE = True
except ImportError as e:
    print(f"⚠️  Import error: {e}")
    IMPORTS_AVAILABLE = False

def create_test_audio_file(filename: str, duration: float = 2.0,
                          frequency: float = 440, sample_rate: int = 44100) -> str:
    """
    Create a test WAV file for testing audio conversion.

    Args:
        filename: Output filename
        duration: Duration in seconds
        frequency: Tone frequency in Hz
        sample_rate: Sample rate in Hz

    Returns:
        Path to created audio file
    """
    try:
        # Generate sine wave
        t = np.linspace(0, duration, int(sample_rate * duration))
        audio_data = np.sin(2 * np.pi * frequency * t)

        # Convert to 16-bit integers
        audio_data = (audio_data * 32767).astype(np.int16)

        # Write WAV file
        with wave.open(filename, 'w') as wav_file:
            wav_file.setnchannels(1)  # Mono
            wav_file.setsampwidth(2)  # 2 bytes per sample
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data.tobytes())

        print(f"✅ Created test audio file: {filename}")
        return filename

    except Exception as e:
        print(f"❌ Failed to create test audio file: {e}")
        return ""

def test_audio_converter():
    """Test the AudioConverter class."""
    print("\n🔧 Testing AudioConverter")
    print("-" * 40)

    if not IMPORTS_AVAILABLE:
        print("❌ Cannot test - imports not available")
        return False

    try:
        converter = AudioConverter()

        # Create test audio file
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = os.path.join(temp_dir, "test_input.wav")
            create_test_audio_file(test_file)

            if not os.path.exists(test_file):
                print("❌ Failed to create test audio file")
                return False

            # Test format support check
            supported = converter.is_supported_format(test_file)
            print(f"✅ Format support check: {supported}")

            # Test audio info extraction
            info = converter.get_audio_info(test_file)
            print(f"✅ Audio info: {info}")

            # Test conversion
            success, output_path, error = converter.convert_to_wav(test_file)

            if success:
                print(f"✅ Conversion successful: {output_path}")

                # Verify output file
                if os.path.exists(output_path):
                    output_info = converter.get_audio_info(output_path)
                    print(f"✅ Output info: {output_info}")
                else:
                    print("❌ Output file not found")
                    return False
            else:
                print(f"❌ Conversion failed: {error}")
                return False

        converter.cleanup()
        print("✅ AudioConverter test passed")
        return True

    except Exception as e:
        print(f"❌ AudioConverter test failed: {e}")
        return False

def test_message_handler():
    """Test the ChatMessageHandler class."""
    print("\n📨 Testing ChatMessageHandler")
    print("-" * 40)

    if not IMPORTS_AVAILABLE:
        print("❌ Cannot test - imports not available")
        return False

    try:
        handler = ChatMessageHandler()

        # Create test audio file
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = os.path.join(temp_dir, "test_message.wav")
            create_test_audio_file(test_file, duration=1.0)

            # Test message with audio attachment
            message_with_audio = {
                "text": "Test voice message",
                "user_id": "test_user",
                "attachments": [{
                    "filename": "voice.wav",
                    "content_type": "audio/wav",
                    "path": test_file
                }]
            }

            # Process the message
            processed = handler.process_message(message_with_audio)

            print(f"✅ Processed message: {len(processed.get('attachments', []))} attachments")

            # Check if attachment was processed
            if processed.get('attachments'):
                attachment = processed['attachments'][0]
                if 'conversion_info' in attachment:
                    print("✅ Audio attachment was converted")
                else:
                    print("ℹ️  Audio attachment was already in correct format")

            # Test getting converted files
            converted_files = handler.get_converted_audio_files()
            print(f"✅ Found {len(converted_files)} converted files")

        handler.cleanup()
        print("✅ ChatMessageHandler test passed")
        return True

    except Exception as e:
        print(f"❌ ChatMessageHandler test failed: {e}")
        return False

async def test_voice_banking_assistant():
    """Test the VoiceBankingAssistant integration."""
    print("\n🎤 Testing VoiceBankingAssistant")
    print("-" * 40)

    if not IMPORTS_AVAILABLE:
        print("❌ Cannot test - imports not available")
        return False

    try:
        assistant = VoiceBankingAssistant()

        # Test 1: Text-only message
        print("Test 1: Text-only banking query")
        response = await assistant.handle_text_with_audio("What is my account balance?")
        print(f"✅ Text response received: {len(response)} characters")

        # Test 2: Message with audio file
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = os.path.join(temp_dir, "voice_command.wav")
            create_test_audio_file(test_file, duration=0.5)

            print("Test 2: Voice message processing")
            response = await assistant.handle_voice_message(test_file)
            print(f"✅ Voice response received: {len(response)} characters")

            # Test 3: Combined text and audio
            print("Test 3: Combined text and audio")
            response = await assistant.handle_text_with_audio(
                "I need help with my account", test_file
            )
            print(f"✅ Combined response received: {len(response)} characters")

        assistant.cleanup()
        print("✅ VoiceBankingAssistant test passed")
        return True

    except Exception as e:
        print(f"❌ VoiceBankingAssistant test failed: {e}")
        return False

def test_convenience_function():
    """Test the convenience convert_audio_message function."""
    print("\n🔄 Testing convert_audio_message function")
    print("-" * 40)

    if not IMPORTS_AVAILABLE:
        print("❌ Cannot test - imports not available")
        return False

    try:
        # Create test audio file
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = os.path.join(temp_dir, "convenience_test.wav")
            create_test_audio_file(test_file)

            # Test conversion
            success, wav_path, error = convert_audio_message(test_file, temp_dir)

            if success:
                print(f"✅ Convenience function successful: {wav_path}")

                # Verify output
                if os.path.exists(wav_path):
                    print("✅ Output file exists")
                else:
                    print("❌ Output file missing")
                    return False
            else:
                print(f"❌ Convenience function failed: {error}")
                return False

        print("✅ Convenience function test passed")
        return True

    except Exception as e:
        print(f"❌ Convenience function test failed: {e}")
        return False

def check_dependencies():
    """Check if required audio processing libraries are available."""
    print("\n📦 Checking Audio Processing Dependencies")
    print("-" * 50)

    dependencies = {
        'wave': 'Built-in Python module',
        'numpy': 'Numerical computing',
        'pydub': 'Audio manipulation',
        'librosa': 'Audio analysis',
        'soundfile': 'Audio file I/O',
        'openai': 'OpenAI API client'
    }

    available = {}

    for dep, description in dependencies.items():
        try:
            __import__(dep)
            print(f"✅ {dep:12} - {description}")
            available[dep] = True
        except ImportError:
            print(f"❌ {dep:12} - {description} (not installed)")
            available[dep] = False

    # Check for ffmpeg
    try:
        import subprocess
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
        if result.returncode == 0:
            print(f"✅ {'ffmpeg':12} - Audio/video processing tool")
            available['ffmpeg'] = True
        else:
            print(f"❌ {'ffmpeg':12} - Audio/video processing tool (not working)")
            available['ffmpeg'] = False
    except FileNotFoundError:
        print(f"❌ {'ffmpeg':12} - Audio/video processing tool (not installed)")
        available['ffmpeg'] = False

    return available

async def run_all_tests():
    """Run all audio system tests."""
    print("🎵 Zaman Bank Audio System Test Suite")
    print("=" * 60)

    # Check dependencies first
    deps = check_dependencies()

    if not IMPORTS_AVAILABLE:
        print("\n❌ Cannot run tests - core imports failed")
        print("Make sure you're running from the correct directory and all modules are available")
        return

    # Run tests
    test_results = []

    print("\n" + "=" * 60)
    test_results.append(test_audio_converter())
    test_results.append(test_message_handler())
    test_results.append(await test_voice_banking_assistant())
    test_results.append(test_convenience_function())

    # Summary
    print("\n" + "=" * 60)
    print("📊 Test Results Summary")
    print("-" * 30)

    passed = sum(test_results)
    total = len(test_results)

    print(f"Tests passed: {passed}/{total}")

    if passed == total:
        print("🎉 All tests passed! Audio system is working correctly.")
    else:
        print("⚠️  Some tests failed. Check the logs above for details.")

    # Installation recommendations
    print("\n💡 Installation Recommendations:")
    print("-" * 40)

    if not deps.get('pydub', False):
        print("pip install pydub")
    if not deps.get('librosa', False):
        print("pip install librosa soundfile")
    if not deps.get('ffmpeg', False):
        print("# Install ffmpeg for additional audio format support")
        print("# macOS: brew install ffmpeg")
        print("# Ubuntu: sudo apt install ffmpeg")
        print("# Windows: Download from https://ffmpeg.org/")

if __name__ == "__main__":
    asyncio.run(run_all_tests())