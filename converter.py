import fitz
import pdfplumber
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.section import WD_SECTION_START
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from utils import pdf_pt_to_word_pt, map_font_weight, get_color_from_int, is_inside, boxes_overlap, run_ocr
import os
from PIL import Image, ImageDraw

def set_number_of_columns(section, num_cols):
    sectPr = section._sectPr
    cols = sectPr.xpath('./w:cols')
    if not cols:
        cols = OxmlElement('w:cols')
        sectPr.append(cols)
    else:
        cols = cols[0]
    cols.set(qn('w:num'), str(num_cols))
    cols.set(qn('w:space'), '720')
    cols.set(qn('w:equalWidth'), '1')

class LayoutAwareConverter:
    def __init__(self, pdf_path, output_path, high_accuracy=False, debug=False):
        self.pdf_path = pdf_path
        self.output_path = output_path
        self.high_accuracy = high_accuracy
        self.debug = debug
        self.doc = Document()
        self.current_columns = 1
        
        # Adjust margins
        sections = self.doc.sections
        for section in sections:
            section.top_margin = Inches(0.5)
            section.bottom_margin = Inches(0.5)
            section.left_margin = Inches(0.5)
            section.right_margin = Inches(0.5)

    def convert(self):
        print(f"Opening PDF: {self.pdf_path}")
        with pdfplumber.open(self.pdf_path) as pl_pdf:
            fitz_pdf = fitz.open(self.pdf_path)
            
            for i in range(len(fitz_pdf)):
                print(f"Processing page {i+1}...")
                fitz_page = fitz_pdf[i]
                pl_page = pl_pdf.pages[i]
                
                # High Accuracy: Check if page is image-based (little text)
                text_content = fitz_page.get_text().strip()
                if self.high_accuracy and len(text_content) < 50:
                    print(f"Page {i+1} seems to be a scan. Running OCR...")
                    self.process_page_ocr(fitz_page, i)
                else:
                    self.process_page(fitz_page, pl_page, i)
            
            fitz_pdf.close()
        
        self.doc.save(self.output_path)
        print(f"Saved Word document to: {self.output_path}")

    def process_page(self, fitz_page, pl_page, page_idx):
        # 1. Detect Tables
        tables = pl_page.find_tables()
        table_bboxes = [t.bbox for t in tables] # (x0, y0, x1, y1)
        
        if self.debug:
            self.save_debug_image(fitz_page, table_bboxes, page_idx)
        
        # 2. Extract Text Blocks
        page_dict = fitz_page.get_text("dict")
        blocks = page_dict.get("blocks", [])
        
        # Filter and convert blocks
        elements = []
        for b in blocks:
            if b.get("type") != 0:  # Only process text blocks
                continue
                
            bbox = b["bbox"]
            text = "".join(span["text"] for line in b.get("lines", []) for span in line.get("spans", []))
            
            # Skip if inside a table
            is_in_table = False
            for t_bbox in table_bboxes:
                if boxes_overlap(bbox, t_bbox):
                    is_in_table = True
                    break
            
            if not is_in_table and text.strip():
                elements.append({"type": "text", "data": b, "bbox": bbox})
        
        for table in tables:
            elements.append({"type": "table", "data": table, "bbox": table.bbox})
        
        # 3. Group elements into vertical bands
        elements.sort(key=lambda e: e["bbox"][1]) # Sort by y0
        
        bands = []
        if elements:
            current_band = [elements[0]]
            current_max_y = elements[0]["bbox"][3]
            
            for e in elements[1:]:
                y0 = e["bbox"][1]
                y1 = e["bbox"][3]
                
                if y0 <= current_max_y + 10: # 10 pts margin for overlap
                    current_band.append(e)
                    current_max_y = max(current_max_y, y1)
                else:
                    bands.append(current_band)
                    current_band = [e]
                    current_max_y = y1
            if current_band:
                bands.append(current_band)
            
        # 4. Process each band
        for band in bands:
            self.process_band(band, fitz_page.rect.width)

    def process_band(self, band, page_width):
        band.sort(key=lambda e: e["bbox"][0])
        
        left_elements = []
        right_elements = []
        center_x = page_width / 2
        
        has_full_width = False
        for e in band:
            bbox = e["bbox"]
            width = bbox[2] - bbox[0]
            if width > page_width * 0.7:
                has_full_width = True
                
            e_center = (bbox[0] + bbox[2]) / 2
            if e_center < center_x:
                left_elements.append(e)
            else:
                right_elements.append(e)
                
        num_cols = 1 if (has_full_width or not left_elements or not right_elements) else 2
        
        if num_cols == 2:
            new_sec = self.doc.add_section(WD_SECTION_START.CONTINUOUS)
            set_number_of_columns(new_sec, 2)
            self.current_columns = 2
        elif num_cols == 1 and self.current_columns != 1:
            new_sec = self.doc.add_section(WD_SECTION_START.CONTINUOUS)
            set_number_of_columns(new_sec, 1)
            self.current_columns = 1
            
        if num_cols == 1:
            band.sort(key=lambda e: (e["bbox"][1], e["bbox"][0]))
            for e in band:
                if e["type"] == "text":
                    left_indent = e["bbox"][0] - 36
                    self.add_text_block_to_doc(e["data"], page_width, left_indent)
                elif e["type"] == "table":
                    self.add_pl_table_to_doc(e["data"])
        else:
            left_elements.sort(key=lambda e: e["bbox"][1])
            right_elements.sort(key=lambda e: e["bbox"][1])
            
            for e in left_elements:
                if e["type"] == "text":
                    left_indent = e["bbox"][0] - 36
                    self.add_text_block_to_doc(e["data"], page_width / 2, left_indent, center_x=page_width * 0.25)
                elif e["type"] == "table":
                    self.add_pl_table_to_doc(e["data"])
                    
            p = self.doc.add_paragraph()
            p.add_run().add_break(WD_BREAK.COLUMN)
            
            for e in right_elements:
                if e["type"] == "text":
                    self.add_text_block_to_doc(e["data"], page_width / 2, 0, center_x=page_width * 0.75)
                elif e["type"] == "table":
                    self.add_pl_table_to_doc(e["data"])

    def add_text_block_to_doc(self, block, container_width, left_indent=0, center_x=None):
        paragraph = self.doc.add_paragraph()
        if left_indent > 10:
            paragraph.paragraph_format.left_indent = Pt(left_indent)
        if center_x is None:
            center_x = container_width / 2
        self.fill_paragraph_with_block(paragraph, block, container_width, center_x)

    def fill_paragraph_with_block(self, paragraph, block, container_width=612, center_x=306):
        bbox = block["bbox"]
        block_width = bbox[2] - bbox[0]
        block_center = (bbox[0] + bbox[2]) / 2
        
        center_diff = abs(block_center - center_x)
        
        if container_width > 400:
            if center_diff < 50 and block_width < container_width * 0.8:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif bbox[0] > center_x and block_width < container_width * 0.5:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            elif block_width > container_width * 0.85:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            else:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        else:
            if center_diff < 20 and block_width < container_width * 0.8:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            elif block_width > container_width * 0.85:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            else:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT

        for line in block["lines"]:
            for span in line["spans"]:
                # Sanitize text: remove control characters that might break Word XML
                text = "".join(c for c in span["text"] if ord(c) >= 32 or c in "\n\r\t")
                run = paragraph.add_run(text + " ")
                run.font.size = Pt(pdf_pt_to_word_pt(span["size"]))
                is_bold, is_italic = map_font_weight(span["flags"])
                run.bold = is_bold
                run.italic = is_italic
                run.font.color.rgb = get_color_from_int(span["color"])
                # Only set font name if it's reasonably simple, otherwise skip to avoid corruption
                # run.font.name = span["font"] 

    def add_pl_table_to_doc(self, pl_table):
        table_data = pl_table.extract()
        if not table_data:
            return
        
        rows = len(table_data)
        cols = len(table_data[0]) if rows > 0 else 0
        if cols == 0: return

        table = self.doc.add_table(rows=rows, cols=cols)
        table.style = 'Table Grid'
        
        for r_idx, row_data in enumerate(table_data):
            for c_idx, cell_text in enumerate(row_data):
                if cell_text:
                    # Sanitize table text
                    clean_text = "".join(c for c in str(cell_text) if ord(c) >= 32 or c in "\n\r\t")
                    table.cell(r_idx, c_idx).text = clean_text

    def add_pl_table_to_cell(self, outer_cell, pl_table):
        # Nested tables are tricky in docx, so we'll just extract text for now
        # or we could try to add a nested table if docx supports it well
        table_data = pl_table.extract()
        if not table_data: return
        text = "\n".join([" | ".join([str(c) if c else "" for c in r]) for r in table_data])
        if len(outer_cell.paragraphs) == 1 and not outer_cell.paragraphs[0].text and not outer_cell.paragraphs[0].runs:
            outer_cell.paragraphs[0].text = text
        else:
            outer_cell.add_paragraph(text)

    def process_page_ocr(self, fitz_page, page_idx):
        # Convert page to image for OCR
        pix = fitz_page.get_pixmap()
        img_path = f"page_{page_idx}_temp.png"
        pix.save(img_path)
        
        text = run_ocr(img_path)
        if text.strip():
            self.doc.add_paragraph(text)
        
        if os.path.exists(img_path):
            os.remove(img_path)

    def save_debug_image(self, fitz_page, table_bboxes, page_idx):
        pix = fitz_page.get_pixmap()
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        draw = ImageDraw.Draw(img)
        
        # Draw table boxes in red
        for bbox in table_bboxes:
            draw.rectangle(bbox, outline="red", width=3)
        
        # Draw text block boxes in blue
        text_data = fitz_page.get_text("dict")
        for block in text_data["blocks"]:
            draw.rectangle(block["bbox"], outline="blue", width=1)
            
        debug_path = f"debug_page_{page_idx+1}.png"
        img.save(debug_path)
        print(f"Debug image saved to {debug_path}")
