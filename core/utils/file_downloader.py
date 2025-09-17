import os
import uuid
import requests
from typing import Optional


def download_file(url: str, destination_folder: str) -> str:
    """
    Download a file from the given URL and save it to the destination folder.

    Args:
        url: The URL of the file to download
        destination_folder: The folder where the file should be saved

    Returns:
        str: The full path to the downloaded file

    Raises:
        Exception: If download fails or destination folder doesn't exist
    """
    try:
        # Ensure destination folder exists
        if not os.path.exists(destination_folder):
            os.makedirs(destination_folder)

        # Generate unique filename using UUID
        file_extension = _get_file_extension_from_url(url)
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        destination_path = os.path.join(destination_folder, unique_filename)

        # Download the file
        response = requests.get(url, stream=True)
        response.raise_for_status()

        # Save the file
        with open(destination_path, 'wb') as file:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    file.write(chunk)

        return destination_path

    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to download file from {url}: {str(e)}")
    except OSError as e:
        raise Exception(f"Failed to save file to {destination_folder}: {str(e)}")
    except Exception as e:
        raise Exception(f"Unexpected error during file download: {str(e)}")


def _get_file_extension_from_url(url: str) -> str:
    """
    Extract file extension from URL.

    Args:
        url: The URL to extract extension from

    Returns:
        str: File extension including the dot (e.g., '.mp3', '.jpg')
    """
    # Try to get extension from URL path
    from urllib.parse import urlparse
    path = urlparse(url).path
    _, ext = os.path.splitext(path)

    # If no extension found, default to empty string
    return ext if ext else ''
