"""
Script to create sample PDF files for testing.
"""
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
import os

def create_sample_pdf():
    """Create a sample PDF file for testing."""
    pdf_path = os.path.join(os.path.dirname(__file__), "sample.pdf")
    
    # Create PDF
    c = canvas.Canvas(pdf_path, pagesize=letter)
    
    # Add content to first page
    c.drawString(100, 750, "Sample PDF Document")
    c.drawString(100, 730, "This is a test PDF file created for unit testing.")
    c.drawString(100, 710, "It contains multiple lines of text.")
    c.drawString(100, 690, "Page 1 content.")
    
    # Add a new page
    c.showPage()
    c.drawString(100, 750, "Page 2 Content")
    c.drawString(100, 730, "This is the second page of the test PDF.")
    c.drawString(100, 710, "More test content here.")
    
    # Save the PDF
    c.save()
    print(f"Sample PDF created at: {pdf_path}")

if __name__ == "__main__":
    create_sample_pdf()