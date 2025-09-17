import subprocess
import os
from typing import Optional


class VideoCreator:
    """
    Class for creating video files by combining audio and image using ffmpeg.

    This class handles the video creation process, ensuring proper error handling
    and cleanup of temporary files.
    """

    def create_video(self, audio_path: str, image_path: str, output_path: str) -> bool:
        """
        Create a video file by combining audio and image.

        Args:
            audio_path: Path to the audio file
            image_path: Path to the image file
            output_path: Path where the output video should be saved

        Returns:
            bool: True if video creation was successful, False otherwise

        Note:
            This method uses ffmpeg to create a video where the image is displayed
            for the duration of the audio track.
        """
        try:
            # Ensure output directory exists
            output_dir = os.path.dirname(output_path)
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)

            # ffmpeg command to combine image and audio
            command = [
                'ffmpeg',
                '-loop', '1',  # Loop the image
                '-i', image_path,  # Input image
                '-i', audio_path,  # Input audio
                '-c:v', 'libx264',  # Video codec
                '-tune', 'stillimage',  # Optimize for still image
                '-c:a', 'aac',  # Audio codec
                '-b:a', '192k',  # Audio bitrate
                '-pix_fmt', 'yuv420p',  # Pixel format for compatibility
                '-shortest',  # End when shortest input ends
                '-y',  # Overwrite output file
                output_path
            ]

            # Run ffmpeg command
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )

            # Check if ffmpeg succeeded
            if result.returncode == 0:
                # Verify output file was created
                if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                    return True
                else:
                    print(f"ffmpeg succeeded but output file is missing or empty: {output_path}")
                    return False
            else:
                print(f"ffmpeg failed with return code {result.returncode}")
                print(f"ffmpeg stderr: {result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            print(f"ffmpeg timed out after 300 seconds for {output_path}")
            return False
        except FileNotFoundError:
            print("ffmpeg command not found. Please ensure ffmpeg is installed and in PATH")
            return False
        except Exception as e:
            print(f"Unexpected error during video creation: {str(e)}")
            return False
