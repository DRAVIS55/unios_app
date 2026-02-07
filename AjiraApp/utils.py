import os
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from PIL import Image
import io

def compress_image(image, max_size=(800, 800), quality=85):
    """Compress image to reduce file size"""
    img = Image.open(image)
    
    # Convert RGBA to RGB
    if img.mode in ('RGBA', 'LA'):
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else img)
        img = background
    
    # Resize if larger than max_size
    if img.size[0] > max_size[0] or img.size[1] > max_size[1]:
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
    
    # Save compressed image
    output = io.BytesIO()
    img.save(output, format='JPEG', quality=quality, optimize=True)
    output.seek(0)
    
    return ContentFile(output.read(), name=image.name)

def get_file_type(filename):
    """Get file type from extension"""
    ext = os.path.splitext(filename)[1].lower()
    
    image_exts = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
    audio_exts = ['.mp3', '.wav', '.ogg', '.m4a']
    video_exts = ['.mp4', '.avi', '.mov', '.wmv', '.flv']
    doc_exts = ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx', '.txt']
    
    if ext in image_exts:
        return 'image'
    elif ext in audio_exts:
        return 'audio'
    elif ext in video_exts:
        return 'video'
    elif ext in doc_exts:
        return 'file'
    else:
        return 'file'

def format_file_size(size):
    """Format file size in human readable format"""
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    return f"{size:.1f} TB"