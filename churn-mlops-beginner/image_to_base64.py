import base64

def image_to_base64(path: str) -> str:
    """
    Convert local image file to base64 data URL
    Example output: data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ...
    """
    with open(path, "rb") as image_file:
        encoded_bytes = base64.b64encode(image_file.read())
        base64_string = encoded_bytes.decode('utf-8')          # convert bytes → string
    
    # Guess mime type (you can also hard-code it)
    extension = path.lower().split('.')[-1]
    mime = "image/jpeg" if extension in ['jpg', 'jpeg'] else \
           "image/png"  if extension == 'png' else \
           "image/webp" if extension == 'webp' else "image/jpeg"
    
    return f"data:{mime};base64,{base64_string}"


# ──────────────── Usage example ────────────────
if __name__ == "__main__":
    path = r"C:\Users\bhargavi\Documents\invoice_001.jpg"   # ← change to your file path

    data_url = image_to_base64(path)
    print(data_url[:100] + "...")   # just to see the beginning
