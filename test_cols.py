from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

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

doc = Document()
p = doc.add_paragraph("This is a full width title.")

# Add 2-col section
new_sec = doc.add_section(WD_SECTION_START.CONTINUOUS)
set_number_of_columns(new_sec, 2)

p = doc.add_paragraph("Left column text.")
run = p.add_run()
run.add_break(WD_BREAK.COLUMN)

p = doc.add_paragraph("Right column text.")

doc.save("test_cols.docx")
print("Done")
