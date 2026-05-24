import subprocess
import logging
import time
import cv2
import numpy as np
from django.http import StreamingHttpResponse, HttpResponse
from django.contrib.auth.decorators import login_required

logger = logging.getLogger(__name__)

# RTSP URL and FFMPEG command for streaming
RTSP_URL = 'rtsp://daml:Epson@017@10.19.10.177:554/cam/realmonitor?channel=1&subtype=0'
FFMPEG_COMMAND_STREAM = [
    'ffmpeg',
    '-rtsp_transport', 'tcp',
    '-i', RTSP_URL,
    '-f', 'mjpeg',
    '-q:v', '5',
    'pipe:1'
]

def generate_error_frame():
    """
    Generate an error frame indicating that the stream is unavailable.
    """
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    text = "Stream Not Available"
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 1
    thickness = 2
    text_size = cv2.getTextSize(text, font, font_scale, thickness)[0]
    text_x = (frame.shape[1] - text_size[0]) // 2
    text_y = (frame.shape[0] + text_size[1]) // 2
    cv2.putText(frame, text, (text_x, text_y), font, font_scale, (0, 0, 255), thickness, cv2.LINE_AA)
    ret, buffer = cv2.imencode('.jpg', frame)
    return buffer.tobytes() if ret else None

def gen_frames():
    """
    Generator that uses an FFMPEG subprocess to fetch MJPEG frames from the RTSP stream.
    It parses JPEG frames from stdout and yields them. On failure, it restarts the process.
    """
    error_frame = generate_error_frame()
    while True:
        process = None  # Ensure process is defined before use
        try:
            process = subprocess.Popen(
                FFMPEG_COMMAND_STREAM,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=10**8
            )
            logger.info("Started FFMPEG subprocess for RTSP stream.")

            if process.stdout is None:
                logger.error("FFMPEG did not produce any output.")
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + error_frame + b'\r\n')
                time.sleep(2)
                continue

            buffer = bytearray()
            while True:
                chunk = process.stdout.read(1024)
                if not chunk:
                    logger.error("FFMPEG subprocess returned no data.")
                    break
                buffer.extend(chunk)
                # Find complete JPEG frames in the output buffer.
                while True:
                    start = buffer.find(b'\xff\xd8')
                    end = buffer.find(b'\xff\xd9')
                    if start != -1 and end != -1 and end > start:
                        jpg_frame = buffer[start:end+2]
                        buffer = buffer[end+2:]
                        yield (b'--frame\r\n'
                               b'Content-Type: image/jpeg\r\n\r\n' + jpg_frame + b'\r\n')
                    else:
                        break

        except Exception as e:
            logger.error("Exception during FFMPEG frame processing: %s", str(e))
        finally:
            if process:
                process.kill()
                process.wait()
                logger.warning("FFMPEG subprocess terminated; restarting stream in 2 seconds...")
            time.sleep(2)

@login_required
def video_feed(request):
    """
    Django view to stream video frames via HTTP.
    """
    return StreamingHttpResponse(gen_frames(),
                                 content_type='multipart/x-mixed-replace; boundary=frame')

def capture_screenshot():
    """
    Uses FFMPEG to capture a single frame from the RTSP stream.
    Returns the JPEG image bytes.
    """
    command = [
        'ffmpeg',
        '-rtsp_transport', 'tcp',
        '-i', RTSP_URL,
        '-frames:v', '1',
        '-f', 'image2',
        'pipe:1'
    ]
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        if result.returncode != 0:
            logger.error("FFMPEG screenshot capture failed: %s", result.stderr.decode())
            return None
        return result.stdout
    except Exception as e:
        logger.error("Exception capturing screenshot: %s", str(e))
        return None

@login_required
def take_screenshot(request):
    """
    Django view to take a screenshot (for attendance).
    Returns the captured JPEG image.
    """
    image_bytes = capture_screenshot()
    if image_bytes is None:
        return HttpResponse("Error capturing screenshot", status=500)
    return HttpResponse(image_bytes, content_type="image/jpeg")
