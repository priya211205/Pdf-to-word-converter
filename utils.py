import os
import pytesseract
from PIL import Image
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

def pdf_pt_to_word_pt(pdf_pt):
    """Converts PDF points to Word points (usually 1:1)."""
    return round(float(pdf_pt), 1)

def map_font_weight(flags):
    """
    Maps PyMuPDF font flags to bold/italic.
    Flags bitmask: 2^0=bold, 2^1=italic, 2^2=serif, 2^3=monospaced, etc.
    """
    is_bold = bool(flags & 2**4) or bool(flags & 2**0) # Sometimes bold is bit 0 or 4 depending on font
    is_italic = bool(flags & 2**1)
    return is_bold, is_italic

def get_color_from_int(color_int):
    """Converts integer color to RGBColor."""
    if color_int is None:
        return RGBColor(0, 0, 0)
    # PyMuPDF colors are often 0xRRGGBB
    r = (color_int >> 16) & 255
    g = (color_int >> 8) & 255
    b = color_int & 255
    return RGBColor(r, g, b)

def run_ocr(image_path):
    """Runs OCR on an image using Tesseract."""
    try:
        return pytesseract.image_to_string(Image.open(image_path))
    except Exception as e:
        print(f"OCR Error: {e}")
        return ""

def is_inside(box1, box2):
    """Checks if box1 is inside box2. Boxes are (x0, y0, x1, y1)."""
    return (box1[0] >= box2[0] - 2 and 
            box1[1] >= box2[1] - 2 and 
            box1[2] <= box2[2] + 2 and 
            box1[3] <= box2[3] + 2)

def boxes_overlap(box1, box2):
    """Checks if two boxes overlap."""
    return not (box1[2] < box2[0] or 
                box1[0] > box2[2] or 
                box1[3] < box2[1] or 
                box1[1] > box2[3])
