import re
import base64
from io import BytesIO
from PIL import Image
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image as RLImage, KeepTogether)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus.flowables import HRFlowable

def cleaner(sections : List) -> List:
    pattern = r'^(?:\d+(?:\.\d+)*[\.\)]?|[ivxlcdmIVXLCDM]+[\.\)])\s+'
    cleaned_texts = [re.sub(pattern, '', text) for text in sections]
    return cleaned_texts

def title_cleaner(text):
    pattern = r'^(?:\d+(?:\.\d+)*[\.\)]?|[ivxlcdmIVXLCDM]+[\.\)])\s+'
    cleaned_text = re.sub(pattern, '', text)
    return cleaned_text

def create_style():
    styles = getSampleStyleSheet()
    
    # Title
    styles.add(ParagraphStyle(
        name = 'Ttle',
        parent = styles['Title'],
        fontSize = 28,
        fontName = 'Helvetica-Bold',
        alignment = TA_CENTER,
        spaceBefore = 30,
        spaceAfter = 30,
        textColor = colors.darkblue
    ))
    
    # Main Heading
    for level in range(1, 4):
        font_size = max(22 - (level * 2), 12)
        space_before = max(24 - (level * 4), 12)
        space_after = max(18 - (level * 3), 6)
        
        styles.add(ParagraphStyle(
            name = f'Hdng{level}',
            parent = styles['Heading1'],
            fontSize = font_size,
            fontName = 'Helvetica-Bold',
            alignment = TA_LEFT,
            spaceBefore = space_before,
            spaceAfter = space_after,
            leftIndent = (level - 1) * 20,
            textColor = colors.darkblue if level == 1 else colors.black
        ))

    # Content
    for level in range(1,4):
        indent_Value = 20
        if level == 2:
            indent_Value = 30
        elif level == 3:
            indent_Value = 40
        else:
            indent_Value = 20
            
        styles.add(ParagraphStyle(
            name = f'Content{level}',
            parent = styles['Normal'],
            fontSize = 12,
            fontName = 'Helvetica',
            alignment = TA_JUSTIFY,
            spaceBefore = 6,
            spaceAfter = 12,
            leftIndent = indent_Value,
            rightIndent = 20,
            leading = 14
        ))
    
    # Table of Content
    for level in range(1, 4):
        styles.add(ParagraphStyle(
            name = f'TOC{level}',
            parent = styles['Normal'],
            fontSize = 12,
            fontName = 'Helvetica',
            spaceBefore = 3,
            spaceAfter = 3,
            leftIndent = level * 20,
            leading = 14
        ))
    
    return styles

def infer_section_level(title : str) -> int:
    
    title = title.strip()
    
    if re.match(r'^\d+\.\d+\.\d+', title):
        return 3
    elif re.match(r'^\d+\.\d+', title):
        return 2
    elif re.match(r'^\d+\.', title):
        return 1
    else:
        return 1

def parse_section_hierarchy(sections : List[str]) -> List[Dict[str, Any]]:
    parsed_sections = []
    
    for section in sections:
        section = section.strip()
        if not section:
            continue
        
        number_match = re.match(r'^(\d+(?:\.\d+)*)\.\s*(.+)', section)
        if number_match:
            number = number_match.group(1)
            text = number_match.group(2)
        else:
            number = str(len(parsed_sections) + 1)
            text = title_cleaner(section)
        
        level = infer_section_level(section)
        
        parsed_sections.append({
            'text' : text,
            'level' : level,
            'number' : number,
            'full_text' : section
        })
    
    return parsed_sections

def create_table_of_contents_page(styles, sections : List[Dict[str, Any]]) -> List:
    elements = []
    
    elements.append(Paragraph("Table of Contents", styles['Hdng1']))
    elements.append(HRFlowable(width = '100%', thickness = 2, spaceBefore = 8, spaceAfter = 8))
    elements.append(Spacer(1, 20))
    
    for section in sections:
        toc_style = styles[f'TOC{section["level"]}']
        toc_text = f'{section["number"]}. {section["text"]}'
        elements.append(Paragraph(toc_text, toc_style))
        
    elements.append(PageBreak())
    return elements
        
def html_tables_to_pdf(html_tables, padding = 10):
    pdf_tables = []
    
    for html in html_tables:
        soup = BeautifulSoup(html, 'html.parser')
        rows = soup.find_all('tr')
        
        table_data = []
        for row in rows:
            cols = row.find_all(['td', 'th'])
            table_data.append([col.get_text(strip = True) for col in cols])

        if not table_data:
            continue
        
        rl_table = Table(table_data, hAlign = 'CENTER', vAlign = 'MIDDLE')
        rl_table.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 1, colors.black),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
        ]))
        
        pdf_tables.append(rl_table)
        pdf_tables.append(Spacer(1, padding))
        
    return pdf_tables
        
def create_new_file(sections : List, generated_text : List, existing_content : List, tables : List, images : List):
    """
    Args : 
        sections -> List of all the sections that needed to be present in IEEE 1016 compliant file
        generated_text -> List of generated text which are absent in the given file but needed to be present 
        existing_content -> List of existing content which is already present in the given file 
        tables -> list of all the tables extracted from the file while chunking
        images -> list of all the images in base64 format extracted from the file while chunking
    """
    
    parsed_sections = parse_section_hierarchy(sections)
    
    combined_map = {}
    topic = generated_text[0]
    
    if existing_content:
        for item in existing_content:
            heading = item['heading']
            combined_map[heading] = item['available_content']
        
    if generated_text and len(generated_text) > 1:
        for item in generated_text[1:]:
            heading = item['heading']
            combined_map[heading] = item['generated_text']
        
    ordered_map = [(section, combined_map.get(title_cleaner(section), 'Missing Content')) for section in sections]
    
    # Preparing PDF 
    
    # Styles
    styles = create_style()
    
    # PDF Template
    pdf_buffer = BytesIO()
    doc = SimpleDocTemplate(
        pdf_buffer, 
        pagesize=A4,
        rightMargin=72,
        leftMargin=72,
        topMargin=72,
        bottomMargin=72
    )
    
    elements = []
    
    # First Page
    elements.append(Spacer(1, 2 * inch))
    if isinstance(topic, list):
        topic = " ".join([str(t) for t in topic])
    elements.append(Paragraph(topic, styles['Ttle']))
    elements.append(PageBreak())
    
    # Second Page
    elements.extend(create_table_of_contents_page(styles, parsed_sections))
    
    # Third Page
    if tables:
        html_tables = [table.metadata.text_as_html for table in tables]
        elements.append(Paragraph("Tables", styles['Hdng1']))
        elements.append(HRFlowable(width = '100%', thickness = 2, spaceBefore = 8, spaceAfter = 8))
        elements.append(Spacer(1, 20))
        elements.extend(html_tables_to_pdf(html_tables))
        elements.append(PageBreak())
    
    # Forth Page +
    for section_info in parsed_sections:
        section_text = section_info['text']
        section_level = section_info['level']
        section_number = section_info['number']
        full_section = section_info['full_text']
        
        content = None
        
        cleaned_section = title_cleaner(full_section)
        if cleaned_section in ordered_map:
            content = ordered_map[cleaned_section]
        
        if content is None:
            for key, value in ordered_map:
                if (key.lower().strip() == full_section.lower().strip() or
                    title_cleaner(key).lower().strip() == section_text.lower().strip()):
                    content = value
                    break
        
        if content is None:
            content = "Content not available for this section"
            
        heading_style = styles[f'Hdng{section_level}']    # Removed the {min(section_level, 4)}
        heading_text = f'{section_number}. {section_text}'
        
        elements.append(Paragraph(heading_text, heading_style))
        elements.append(HRFlowable(width = '100%', thickness = 2, spaceBefore = 8, spaceAfter = 8))
        elements.append(Paragraph(content, styles[f'Content{section_level}']))
        elements.append(Spacer(1, 12))
        
        if section_level == 1:
            elements.append(PageBreak())
        
    # Images
    if images:
        elements.append(Paragraph("Images", styles['Hdng1']))
        elements.append(HRFlowable(width = '100%', thickness = 2, spaceBefore = 8, spaceAfter = 8))
        elements.append(Spacer(1, 20))
        for image in images:
            try:
                image_data = base64.b64decode(image)
                img = Image.open(BytesIO(image_data))
                # img_width, img_height = img.size
                buffer = BytesIO()
                img.save(buffer, format = "PNG")
                buffer.seek(0)
                elements.append(RLImage(buffer, width = 300, height = 200))
                elements.append(Spacer(1, 12))
            except Exception as e:
                elements.append(Paragraph(f'Image load Error : {str(e)}', styles['Content']))
                
    doc.build(elements)
    
    # moving to the start of the buffer
    pdf_buffer.seek(0)
    
    # returning buffer to frontend
    return pdf_buffer