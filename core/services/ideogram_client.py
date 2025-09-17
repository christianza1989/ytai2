import os
import requests
from typing import Dict, Any


class IdeogramClient:
    """
    Client for interacting with Ideogram AI image generation API.

    This class handles all communication with Ideogram's API endpoints,
    providing a clean interface for image generation with demo mode support.
    """

    def __init__(self):
        """Initialize the Ideogram client with API key from environment."""
        self.api_key = os.getenv('IDEOGRAM_API_KEY')
        self.base_url = "https://api.ideogram.ai"
        self.headers = {
            'Api-Key': self.api_key,
            'Content-Type': 'application/json'
        } if self.api_key else {}

    def generate_image(self, prompt: str) -> Dict[str, Any]:
        """
        Generate an image based on the given prompt.

        Args:
            prompt: Text description of the image to generate

        Returns:
            Dict with standardized response format:
            {'success': True, 'data': {'image_url': '...'}} on success
            {'success': False, 'error': 'message'} on failure

        Note:
            If IDEOGRAM_API_KEY is not set, returns a placeholder image URL
            from picsum.photos for demo purposes.
        """
        # Demo mode: if no API key, return placeholder
        if not self.api_key:
            return {
                'success': True,
                'data': {
                    'image_url': 'https://picsum.photos/1920/1080?random=1'
                }
            }

        try:
            payload = {
                'prompt': prompt,
                'aspect_ratio': '16x9',
                'model': 'V_2',
                'magic_prompt_option': 'AUTO'
            }

            response = requests.post(
                f"{self.base_url}/v1/ideogram-v3/generate",
                json=payload,
                headers=self.headers
            )

            response.raise_for_status()
            response_data = response.json()

            # Extract image URL from Ideogram response
            # Assuming the response contains 'url' or similar field
            image_url = response_data.get('url') or response_data.get('image_url')
            if not image_url:
                return {
                    'success': False,
                    'error': 'Image URL not found in API response'
                }

            return {
                'success': True,
                'data': {'image_url': image_url}
            }

        except requests.exceptions.RequestException as e:
            return {
                'success': False,
                'error': f"Image generation failed: {str(e)}"
            }
        except Exception as e:
            return {
                'success': False,
                'error': f"Unexpected error: {str(e)}"
            }
