from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

def create_sample_pdf(filename):
    doc = SimpleDocTemplate(filename, pagesize=letter)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    elements.append(Paragraph("Sample Layout-Aware PDF", styles['Title']))
    elements.append(Spacer(1, 12))

    # Text Block
    elements.append(Paragraph("This is a sample document to test the PDF to Word converter. It contains various elements like paragraphs, tables, and formatted text.", styles['Normal']))
    elements.append(Spacer(1, 12))

    # Table
    data = [
        ["Header 1", "Header 2", "Header 3"],
        ["Row 1, Col 1", "Row 1, Col 2", "Row 1, Col 3"],
        ["Row 2, Col 1", "Row 2, Col 2", "Row 2, Col 3"],
        ["Row 3, Col 1", "Row 3, Col 2", "Row 3, Col 3"]
    ]
    t = Table(data)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(t)
    elements.append(Spacer(1, 12))

    # More Text
    elements.append(Paragraph("The converter should be able to detect the table above and recreate it as a native Word table, preserving the grid and text.", styles['Normal']))
    
    doc.build(elements)
    print(f"Sample PDF created: {filename}")

if __name__ == "__main__":
    create_sample_pdf("sample_test.pdf")
