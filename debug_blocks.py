import fitz

doc = fitz.open(r'uploads\f6f3b907-6d5c-4875-9953-5fdbd3943190_Team_6_Paper.pdf')
page = doc[0]
blocks = page.get_text('dict')['blocks']
text_blocks = [b for b in blocks if b.get('type') == 0]

for b in text_blocks[:15]:
    bbox = b['bbox']
    text = "".join([span['text'] for line in b.get('lines', []) for span in line.get('spans', [])])
    print(f"Y: {bbox[1]:.1f}-{bbox[3]:.1f}, X: {bbox[0]:.1f}-{bbox[2]:.1f}, Text: {text[:50].strip()}")
