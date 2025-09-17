"""
Voice Client for AI Music Empire V3

This module provides an abstraction layer for voice synthesis and cloning services,
with support for ElevenLabs and other TTS providers.
"""

import os
import requests
import json
import time
from typing import Dict, List, Optional
from datetime import datetime


class VoiceClient:
    """
    Abstract voice client for text-to-speech and voice cloning.

    Supports multiple providers with a unified interface.
    """

    def __init__(self):
        """Initialize the voice client with API credentials."""
        self.elevenlabs_api_key = os.getenv('ELEVENLABS_API_KEY')
        self.base_url = "https://api.elevenlabs.io/v1"

        # Demo voices for when API key is not available
        self.demo_voices = [
            {
                'voice_id': 'demo-voice-1',
                'name': 'Demo Voice 1',
                'category': 'professional',
                'gender': 'male',
                'accent': 'american'
            },
            {
                'voice_id': 'demo-voice-2',
                'name': 'Demo Voice 2',
                'category': 'casual',
                'gender': 'female',
                'accent': 'british'
            },
            {
                'voice_id': 'demo-voice-3',
                'name': 'Demo Voice 3',
                'category': 'energetic',
                'gender': 'male',
                'accent': 'australian'
            }
        ]

    def get_available_voices(self) -> Dict:
        """
        Get list of available voices from the provider.

        Returns:
            Dict: Response with success status and voice data
        """
        try:
            if self.elevenlabs_api_key:
                # Real API call to ElevenLabs
                headers = {
                    "Accept": "application/json",
                    "xi-api-key": self.elevenlabs_api_key,
                    "Content-Type": "application/json"
                }

                response = requests.get(
                    f"{self.base_url}/voices",
                    headers=headers,
                    timeout=10
                )

                if response.status_code == 200:
                    voices_data = response.json()
                    voices = []

                    for voice in voices_data.get('voices', []):
                        voices.append({
                            'voice_id': voice.get('voice_id'),
                            'name': voice.get('name'),
                            'category': voice.get('category', 'uncategorized'),
                            'gender': voice.get('labels', {}).get('gender', 'unknown'),
                            'accent': voice.get('labels', {}).get('accent', 'unknown'),
                            'age': voice.get('labels', {}).get('age', 'unknown'),
                            'language': voice.get('labels', {}).get('language', 'en'),
                            'provider': 'elevenlabs'
                        })

                    return {
                        'success': True,
                        'data': voices,
                        'provider': 'elevenlabs',
                        'count': len(voices)
                    }
                else:
                    return {
                        'success': False,
                        'error': f"ElevenLabs API error: {response.status_code}",
                        'data': []
                    }
            else:
                # Demo mode - return mock voices
                return {
                    'success': True,
                    'data': self.demo_voices,
                    'provider': 'demo',
                    'count': len(self.demo_voices),
                    'message': 'Using demo voices - add ELEVENLABS_API_KEY for real voices'
                }

        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f"Network error: {str(e)}",
                'data': []
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Unexpected error: {str(e)}",
                'data': []
            }

    def synthesize_voice(self, voice_id: str, text: str,
                        stability: float = 0.5,
                        similarity_boost: float = 0.8,
                        style_exaggeration: float = 0.0,
                        speaker_boost: bool = True) -> Dict:
        """
        Synthesize speech from text using the specified voice.

        Args:
            voice_id: ID of the voice to use
            text: Text to synthesize
            stability: Voice stability (0.0 to 1.0)
            similarity_boost: Similarity to original voice (0.0 to 1.0)
            style_exaggeration: Style exaggeration (0.0 to 1.0)
            speaker_boost: Whether to boost speaker clarity

        Returns:
            Dict: Response with success status and audio data
        """
        try:
            if self.elevenlabs_api_key:
                # Real API call to ElevenLabs
                headers = {
                    "Accept": "audio/mpeg",
                    "Content-Type": "application/json",
                    "xi-api-key": self.elevenlabs_api_key
                }

                payload = {
                    "text": text,
                    "model_id": "eleven_monolingual_v1",
                    "voice_settings": {
                        "stability": stability,
                        "similarity_boost": similarity_boost,
                        "style": style_exaggeration,
                        "use_speaker_boost": speaker_boost
                    }
                }

                response = requests.post(
                    f"{self.base_url}/text-to-speech/{voice_id}",
                    json=payload,
                    headers=headers,
                    timeout=30
                )

                if response.status_code == 200:
                    # Save audio to temporary file
                    timestamp = int(time.time())
                    filename = f"voice_synthesis_{voice_id}_{timestamp}.mp3"
                    temp_dir = os.path.join(os.getcwd(), 'temp_audio')

                    # Create temp directory if it doesn't exist
                    os.makedirs(temp_dir, exist_ok=True)

                    file_path = os.path.join(temp_dir, filename)

                    with open(file_path, 'wb') as f:
                        f.write(response.content)

                    return {
                        'success': True,
                        'data': {
                            'file_path': file_path,
                            'file_url': f'/temp_audio/{filename}',
                            'voice_id': voice_id,
                            'text_length': len(text),
                            'audio_length_bytes': len(response.content),
                            'provider': 'elevenlabs'
                        }
                    }
                else:
                    return {
                        'success': False,
                        'error': f"ElevenLabs API error: {response.status_code} - {response.text}"
                    }
            else:
                # Demo mode - simulate synthesis
                timestamp = int(time.time())
                filename = f"demo_voice_{voice_id}_{timestamp}.mp3"

                # Create a demo audio file (just copy a placeholder)
                temp_dir = os.path.join(os.getcwd(), 'temp_audio')
                os.makedirs(temp_dir, exist_ok=True)

                demo_file_path = os.path.join(temp_dir, filename)

                # Create a simple demo file (in real implementation, you'd have a sample audio)
                with open(demo_file_path, 'wb') as f:
                    # Write some dummy data to simulate an audio file
                    f.write(b'DEMO_AUDIO_DATA_' + text.encode('utf-8')[:100])

                return {
                    'success': True,
                    'data': {
                        'file_path': demo_file_path,
                        'file_url': f'/temp_audio/{filename}',
                        'voice_id': voice_id,
                        'text_length': len(text),
                        'audio_length_bytes': len(text) * 10,  # Mock size
                        'provider': 'demo',
                        'message': 'Demo mode - this is not real audio'
                    }
                }

        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f"Network error: {str(e)}"
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Unexpected error: {str(e)}"
            }

    def get_voice_details(self, voice_id: str) -> Dict:
        """
        Get detailed information about a specific voice.

        Args:
            voice_id: ID of the voice to get details for

        Returns:
            Dict: Voice details
        """
        try:
            if self.elevenlabs_api_key and not voice_id.startswith('demo-'):
                # Real API call
                headers = {
                    "Accept": "application/json",
                    "xi-api-key": self.elevenlabs_api_key
                }

                response = requests.get(
                    f"{self.base_url}/voices/{voice_id}",
                    headers=headers,
                    timeout=10
                )

                if response.status_code == 200:
                    voice_data = response.json()
                    return {
                        'success': True,
                        'data': voice_data
                    }
                else:
                    return {
                        'success': False,
                        'error': f"API error: {response.status_code}"
                    }
            else:
                # Demo mode
                for voice in self.demo_voices:
                    if voice['voice_id'] == voice_id:
                        return {
                            'success': True,
                            'data': {
                                'voice_id': voice['voice_id'],
                                'name': voice['name'],
                                'category': voice['category'],
                                'labels': {
                                    'gender': voice['gender'],
                                    'accent': voice['accent']
                                },
                                'provider': 'demo'
                            }
                        }

                return {
                    'success': False,
                    'error': 'Voice not found'
                }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }

    def get_usage_stats(self) -> Dict:
        """
        Get usage statistics for the voice service.

        Returns:
            Dict: Usage statistics
        """
        try:
            if self.elevenlabs_api_key:
                headers = {
                    "Accept": "application/json",
                    "xi-api-key": self.elevenlabs_api_key
                }

                response = requests.get(
                    f"{self.base_url}/user/subscription",
                    headers=headers,
                    timeout=10
                )

                if response.status_code == 200:
                    usage_data = response.json()
                    return {
                        'success': True,
                        'data': usage_data
                    }
                else:
                    return {
                        'success': False,
                        'error': f"API error: {response.status_code}"
                    }
            else:
                # Demo mode
                return {
                    'success': True,
                    'data': {
                        'tier': 'demo',
                        'character_count': 100000,
                        'character_limit': 100000,
                        'status': 'active',
                        'message': 'Demo mode - unlimited usage'
                    }
                }

        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
