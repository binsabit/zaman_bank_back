"""
Audio conversion utilities for chat messages.
Handles conversion of various audio formats to WAV format.
"""

import os
import tempfile
import logging
from pathlib import Path
from typing import Optional, Tuple, Union
import wave
import io

# Optional imports with fallbacks
try:
    import pydub
    from pydub import AudioSegment
    PYDUB_AVAILABLE = True
except ImportError:
    PYDUB_AVAILABLE = False

try:
    import librosa
    import soundfile as sf
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AudioConverter:
    """
    Handles conversion of audio files to WAV format.
    Supports multiple audio formats and conversion methods.
    """

    SUPPORTED_FORMATS = {
        '.mp3', '.m4a', '.aac', '.ogg', '.flac', '.opus',
        '.wma', '.webm', '.3gp', '.amr', '.wav'
    }

    def __init__(self):
        self.temp_dir = tempfile.mkdtemp(prefix="audio_convert_")
        logger.info(f"AudioConverter initialized with temp directory: {self.temp_dir}")

    def is_supported_format(self, file_path: Union[str, Path]) -> bool:
        """Check if the audio format is supported."""
        file_path = Path(file_path)
        return file_path.suffix.lower() in self.SUPPORTED_FORMATS

    def convert_to_wav(self,
                      input_file: Union[str, Path, bytes],
                      output_file: Optional[Union[str, Path]] = None,
                      sample_rate: int = 16000,
                      channels: int = 1) -> Tuple[bool, str, Optional[str]]:
        """
        Convert audio file to WAV format.

        Args:
            input_file: Path to input file or bytes data
            output_file: Path for output WAV file (optional)
            sample_rate: Target sample rate (default: 16000 Hz)
            channels: Number of channels (default: 1 for mono)

        Returns:
            Tuple of (success: bool, output_path: str, error_message: Optional[str])
        """
        try:
            # Handle bytes input
            if isinstance(input_file, bytes):
                input_file = self._save_bytes_to_temp_file(input_file)

            input_path = Path(input_file)

            # Check if file exists
            if not input_path.exists():
                return False, "", f"Input file does not exist: {input_path}"

            # Check format support
            if not self.is_supported_format(input_path):
                return False, "", f"Unsupported audio format: {input_path.suffix}"

            # Generate output filename if not provided
            if output_file is None:
                output_file = self._generate_output_filename(input_path)

            output_path = Path(output_file)

            # If input is already WAV with correct specs, just copy
            if input_path.suffix.lower() == '.wav':
                if self._check_wav_specs(input_path, sample_rate, channels):
                    if input_path != output_path:
                        output_path.write_bytes(input_path.read_bytes())
                    return True, str(output_path), None

            # Try conversion methods in order of preference
            conversion_methods = [
                self._convert_with_pydub,
                self._convert_with_librosa,
                self._convert_with_ffmpeg
            ]

            for method in conversion_methods:
                try:
                    success = method(input_path, output_path, sample_rate, channels)
                    if success:
                        logger.info(f"Successfully converted {input_path} to {output_path}")
                        return True, str(output_path), None
                except Exception as e:
                    logger.warning(f"Conversion method {method.__name__} failed: {e}")
                    continue

            return False, "", "All conversion methods failed"

        except Exception as e:
            logger.error(f"Audio conversion error: {e}")
            return False, "", str(e)

    def _save_bytes_to_temp_file(self, audio_bytes: bytes) -> str:
        """Save audio bytes to a temporary file."""
        temp_file = os.path.join(self.temp_dir, "temp_audio")
        with open(temp_file, 'wb') as f:
            f.write(audio_bytes)
        return temp_file

    def _generate_output_filename(self, input_path: Path) -> str:
        """Generate output filename for WAV file."""
        base_name = input_path.stem
        output_path = os.path.join(self.temp_dir, f"{base_name}.wav")
        return output_path

    def _check_wav_specs(self, wav_path: Path, target_rate: int, target_channels: int) -> bool:
        """Check if WAV file already meets target specifications."""
        try:
            with wave.open(str(wav_path), 'rb') as wav_file:
                return (wav_file.getframerate() == target_rate and
                       wav_file.getnchannels() == target_channels)
        except:
            return False

    def _convert_with_pydub(self, input_path: Path, output_path: Path,
                           sample_rate: int, channels: int) -> bool:
        """Convert using pydub library."""
        if not PYDUB_AVAILABLE:
            raise ImportError("pydub not available")

        # Load audio file
        audio = AudioSegment.from_file(str(input_path))

        # Convert to target specifications
        audio = audio.set_frame_rate(sample_rate)
        audio = audio.set_channels(channels)
        audio = audio.set_sample_width(2)  # 16-bit

        # Export as WAV
        audio.export(str(output_path), format="wav")
        return True

    def _convert_with_librosa(self, input_path: Path, output_path: Path,
                             sample_rate: int, channels: int) -> bool:
        """Convert using librosa and soundfile."""
        if not LIBROSA_AVAILABLE:
            raise ImportError("librosa not available")

        # Load audio file
        audio_data, _ = librosa.load(str(input_path), sr=sample_rate, mono=(channels == 1))

        # Save as WAV
        sf.write(str(output_path), audio_data, sample_rate)
        return True

    def _convert_with_ffmpeg(self, input_path: Path, output_path: Path,
                            sample_rate: int, channels: int) -> bool:
        """Convert using ffmpeg command line tool."""
        try:
            import subprocess

            cmd = [
                'ffmpeg', '-y',  # -y to overwrite existing files
                '-i', str(input_path),
                '-ar', str(sample_rate),
                '-ac', str(channels),
                '-acodec', 'pcm_s16le',
                str(output_path)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            return result.returncode == 0

        except (subprocess.SubprocessError, FileNotFoundError, subprocess.TimeoutExpired):
            raise ImportError("ffmpeg not available or failed")

    def get_audio_info(self, file_path: Union[str, Path]) -> dict:
        """Get basic information about an audio file."""
        info = {
            'format': None,
            'duration': None,
            'sample_rate': None,
            'channels': None,
            'size_bytes': None
        }

        try:
            file_path = Path(file_path)
            info['size_bytes'] = file_path.stat().st_size
            info['format'] = file_path.suffix.lower()

            if PYDUB_AVAILABLE:
                try:
                    audio = AudioSegment.from_file(str(file_path))
                    info['duration'] = len(audio) / 1000.0  # Convert to seconds
                    info['sample_rate'] = audio.frame_rate
                    info['channels'] = audio.channels
                except:
                    pass

            elif file_path.suffix.lower() == '.wav':
                try:
                    with wave.open(str(file_path), 'rb') as wav_file:
                        frames = wav_file.getnframes()
                        rate = wav_file.getframerate()
                        info['duration'] = frames / rate
                        info['sample_rate'] = rate
                        info['channels'] = wav_file.getnchannels()
                except:
                    pass

        except Exception as e:
            logger.error(f"Error getting audio info: {e}")

        return info

    def cleanup(self):
        """Clean up temporary files."""
        try:
            import shutil
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            logger.info(f"Cleaned up temporary directory: {self.temp_dir}")
        except Exception as e:
            logger.warning(f"Failed to cleanup temp directory: {e}")

    def __del__(self):
        """Cleanup when object is destroyed."""
        self.cleanup()


def convert_audio_message(audio_data: Union[str, Path, bytes],
                         output_dir: Optional[str] = None) -> Tuple[bool, str, Optional[str]]:
    """
    Convenience function to convert audio from chat messages.

    Args:
        audio_data: Audio file path or bytes data
        output_dir: Directory for output file (optional)

    Returns:
        Tuple of (success: bool, wav_file_path: str, error_message: Optional[str])
    """
    converter = AudioConverter()

    try:
        # Generate output path
        output_file = None
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            if isinstance(audio_data, (str, Path)):
                base_name = Path(audio_data).stem
            else:
                base_name = "audio_message"
            output_file = os.path.join(output_dir, f"{base_name}.wav")

        # Convert to WAV
        success, wav_path, error = converter.convert_to_wav(
            audio_data,
            output_file,
            sample_rate=16000,  # Good for speech recognition
            channels=1  # Mono for efficiency
        )

        return success, wav_path, error

    finally:
        converter.cleanup()


# Example usage and testing
if __name__ == "__main__":
    def test_audio_converter():
        """Test the audio converter with a sample audio file."""
        converter = AudioConverter()

        print("🎵 Testing Audio Converter")
        print("=" * 40)

        # Test with a hypothetical audio file
        test_file = "test_audio.mp3"  # This would be an actual file

        if os.path.exists(test_file):
            # Get audio info
            info = converter.get_audio_info(test_file)
            print(f"Audio Info: {info}")

            # Convert to WAV
            success, wav_path, error = converter.convert_to_wav(test_file)

            if success:
                print(f"✅ Conversion successful: {wav_path}")

                # Get info about converted file
                wav_info = converter.get_audio_info(wav_path)
                print(f"WAV Info: {wav_info}")
            else:
                print(f"❌ Conversion failed: {error}")
        else:
            print(f"Test file {test_file} not found")
            print("Available libraries:")
            print(f"  - pydub: {PYDUB_AVAILABLE}")
            print(f"  - librosa: {LIBROSA_AVAILABLE}")

        converter.cleanup()

    test_audio_converter()