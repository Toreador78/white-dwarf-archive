import webbrowser
import os

def open_pdf_at_page(file_path, page):
    if not file_path:
        return False
    # Pfad normalisieren
    abs_path = os.path.abspath(file_path)
    # Browser-Parameter für PDF-Seiten
    url = f"file://{abs_path}#page={page}"
    webbrowser.open(url)
    return True