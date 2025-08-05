"""
Script to create sample DOCX files for testing.
"""
from docx import Document
from docx.shared import Inches
import os

def create_sample_docx():
    """Create a sample DOCX file for testing."""
    docx_path = os.path.join(os.path.dirname(__file__), "sample.docx")
    
    # Create document
    doc = Document()
    
    # Add title
    title = doc.add_heading('Sample DOCX Document', 0)
    
    # Add paragraphs
    doc.add_paragraph('This is a test DOCX file created for unit testing.')
    doc.add_paragraph('It contains multiple paragraphs of text.')
    
    # Add a list
    doc.add_paragraph('Here is a bulleted list:', style='List Bullet')
    doc.add_paragraph('First item', style='List Bullet')
    doc.add_paragraph('Second item', style='List Bullet')
    doc.add_paragraph('Third item', style='List Bullet')
    
    # Add a table
    table = doc.add_table(rows=3, cols=3)
    table.style = 'Table Grid'
    
    # Fill table with sample data
    cells = table.rows[0].cells
    cells[0].text = 'Name'
    cells[1].text = 'Age'
    cells[2].text = 'City'
    
    cells = table.rows[1].cells
    cells[0].text = 'John Doe'
    cells[1].text = '30'
    cells[2].text = 'New York'
    
    cells = table.rows[2].cells
    cells[0].text = 'Jane Smith'
    cells[1].text = '25'
    cells[2].text = 'Los Angeles'
    
    # Add more content
    doc.add_paragraph('This document also contains a table as shown above.')
    doc.add_paragraph('Additional paragraph for testing word count and page estimation.')
    
    # Set document properties
    doc.core_properties.title = 'Test Document'
    doc.core_properties.author = 'Test Author'
    doc.core_properties.subject = 'Unit Testing'
    doc.core_properties.keywords = 'test, docx, sample'
    doc.core_properties.comments = 'Created for unit testing purposes'
    
    # Save the document
    doc.save(docx_path)
    print(f"Sample DOCX created at: {docx_path}")

if __name__ == "__main__":
    create_sample_docx()