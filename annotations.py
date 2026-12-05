"""Simple retained PDF text annotations for fictional demonstration (not visual redlining)."""
def annotate_pdf(data,page_number,comment,actor):
    import fitz
    if not comment.strip(): raise ValueError('Enter a correction comment')
    doc=fitz.open(stream=data,filetype='pdf')
    try:
        if not 1<=page_number<=len(doc): raise ValueError('Invalid page number')
        page=doc[page_number-1]
        rect=fitz.Rect(24,24,min(420,page.rect.width-24),min(110,page.rect.height-24))
        note=page.add_text_annot(rect.tl,f'{actor} | Page {page_number}: {comment}')
        note.set_info(title=actor,content=comment)
        note.update()
        return doc.tobytes(garbage=4,deflate=True)
    finally: doc.close()
