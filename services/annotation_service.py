from PIL import Image, ImageDraw, ImageFont
from config import ANNOTATED_DIR

def annotate_image(image_path, detections, output_name=None):
    image = Image.open(image_path).convert('RGB')
    draw = ImageDraw.Draw(image)
    for det in detections:
        x1, y1, x2, y2 = det['bbox']
        label = f"{det['label']} {det['confidence']:.2f}"
        draw.rectangle([x1, y1, x2, y2], outline='#12D9FF', width=4)
        text_box = draw.textbbox((x1, y1), label)
        draw.rectangle([text_box[0], text_box[1]-2, text_box[2]+4, text_box[3]+2], fill='#020B2D')
        draw.text((x1+2, y1), label, fill='white')
    name = output_name or (str(hash(str(image_path))) + '.jpg')
    dest = ANNOTATED_DIR / name
    image.save(dest, quality=92)
    return str(dest)
