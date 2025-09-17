import os
import requests
from typing import Dict, Any


class SunoClient:
    """
    Client for interacting with Suno AI music generation API.

    This class handles all communication with Suno's API endpoints,
    providing a clean interface for music generation and status checking.
    """

    def __init__(self):
        """Initialize the Suno client with API key from environment."""
        self.api_key = os.getenv('SUNO_API_KEY')
        if not self.api_key:
            raise ValueError("SUNO_API_KEY environment variable is required")

        self.base_url = "https://api.sunoapi.org"
        self.headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }

        # Character limits according to Suno API docs
        self.limits = {
            'prompt': 2000,
            'style': 200,
            'title': 100
        }

    def _send_request(self, method: str, endpoint: str, data: Dict = None) -> Dict:
        """
        Private method to send HTTP requests to Suno API.

        Args:
            method: HTTP method ('GET', 'POST', etc.)
            endpoint: API endpoint (e.g., '/generate')
            data: Request payload for POST requests

        Returns:
            Dict containing the JSON response

        Raises:
            Exception: If request fails or returns error status
        """
        url = f"{self.base_url}{endpoint}"

        try:
            if method.upper() == 'POST':
                response = requests.post(url, json=data, headers=self.headers)
            elif method.upper() == 'GET':
                response = requests.get(url, headers=self.headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")

            response.raise_for_status()  # Raise exception for bad status codes
            return response.json()

        except requests.exceptions.RequestException as e:
            raise Exception(f"Suno API request failed: {str(e)}")

    def _validate_parameters(self, **params) -> None:
        """Validate parameters against API limits."""
        for param_name, value in params.items():
            if param_name in self.limits:
                limit = self.limits[param_name]
                if len(str(value)) > limit:
                    raise ValueError(f"{param_name} exceeds maximum length of {limit} characters")

    def generate_simple(self, prompt: str, instrumental: bool = False, model: str = "chirp-v3-5") -> Dict[str, Any]:
        """
        Generate music using simple mode (customMode: false).

        Args:
            prompt: Text description of the music to generate
            instrumental: Whether to generate instrumental music only
            model: AI model to use (default: chirp-v3-5)

        Returns:
            Dict with standardized response format:
            {'success': True, 'data': {'task_id': '...'}} on success
            {'success': False, 'error': 'message', 'error_code': 'code'} on failure
        """
        try:
            # Validate parameters
            self._validate_parameters(prompt=prompt)

            payload = {
                'prompt': prompt,
                'instrumental': instrumental,
                'model': model,
                'customMode': False
            }

            response = self._send_request('POST', '/generate', payload)

            # Extract task_id from response
            task_id = response.get('task_id') or response.get('id')
            if not task_id:
                return {
                    'success': False,
                    'error': 'Task ID not found in API response'
                }

            return {
                'success': True,
                'data': {'task_id': task_id}
            }

        except ValueError as e:
            return {
                'success': False,
                'error': str(e),
                'error_code': 'validation_error'
            }
        except Exception as e:
            error_code = self._parse_error_code(str(e))
            return {
                'success': False,
                'error': f"Simple music generation failed: {str(e)}",
                'error_code': error_code
            }

    def generate_custom(self, prompt: str, style: str = "", title: str = "",
                       instrumental: bool = False, model: str = "chirp-v3-5") -> Dict[str, Any]:
        """
        Generate music using custom mode (customMode: true).

        Args:
            prompt: Text description of the music to generate
            style: Musical style description
            title: Desired song title
            instrumental: Whether to generate instrumental music only
            model: AI model to use (default: chirp-v3-5)

        Returns:
            Dict with standardized response format:
            {'success': True, 'data': {'task_id': '...'}} on success
            {'success': False, 'error': 'message', 'error_code': 'code'} on failure
        """
        try:
            # Validate parameters
            self._validate_parameters(prompt=prompt, style=style, title=title)

            payload = {
                'prompt': prompt,
                'style': style,
                'title': title,
                'instrumental': instrumental,
                'model': model,
                'customMode': True
            }

            response = self._send_request('POST', '/generate', payload)

            # Extract task_id from response
            task_id = response.get('task_id') or response.get('id')
            if not task_id:
                return {
                    'success': False,
                    'error': 'Task ID not found in API response'
                }

            return {
                'success': True,
                'data': {'task_id': task_id}
            }

        except ValueError as e:
            return {
                'success': False,
                'error': str(e),
                'error_code': 'validation_error'
            }
        except Exception as e:
            error_code = self._parse_error_code(str(e))
            return {
                'success': False,
                'error': f"Custom music generation failed: {str(e)}",
                'error_code': error_code
            }

    def _parse_error_code(self, error_message: str) -> str:
        """Parse error message to extract specific error codes."""
        if '401' in error_message or 'Unauthorized' in error_message:
            return 'invalid_api_key'
        elif '429' in error_message or 'rate limit' in error_message.lower():
            return 'rate_limit_exceeded'
        elif 'insufficient' in error_message.lower() and 'credit' in error_message.lower():
            return 'insufficient_credits'
        else:
            return 'api_error'

    def get_generation_status(self, task_id: str) -> Dict[str, Any]:
        """
        Check the status of a music generation task with detailed track information.

        Args:
            task_id: The task ID returned from generate methods

        Returns:
            Dict with standardized response format:
            {
                'success': True,
                'data': {
                    'status': 'processing' | 'completed' | 'failed',
                    'tracks': [
                        {
                            'title': '...',
                            'audio_url': '...',  // Final download URL
                            'stream_audio_url': '...',  // Progressive streaming URL
                            'image_url': '...',
                            'tags': ['tag1', 'tag2'],
                            'duration': 120
                        }
                    ],
                    'raw_response': {...}
                }
            } on success
            {'success': False, 'error': 'message', 'error_code': 'code'} on failure
        """
        try:
            response = self._send_request('GET', f'/generate/record-info?task_id={task_id}')

            # Process raw response into standardized format
            status = response.get('status', 'unknown')

            tracks = []
            if 'tracks' in response and isinstance(response['tracks'], list):
                for track in response['tracks']:
                    track_info = {
                        'title': track.get('title', ''),
                        'audio_url': track.get('audio_url', ''),
                        'stream_audio_url': track.get('streamAudioUrl', track.get('audio_url', '')),
                        'image_url': track.get('image_url', ''),
                        'tags': track.get('tags', []),
                        'duration': track.get('duration', 0)
                    }
                    tracks.append(track_info)

            return {
                'success': True,
                'data': {
                    'status': status,
                    'tracks': tracks,
                    'raw_response': response
                }
            }

        except Exception as e:
            error_code = self._parse_error_code(str(e))
            return {
                'success': False,
                'error': f"Status check failed: {str(e)}",
                'error_code': error_code
            }
