# services/export_service.py
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.colors import HexColor
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
import re
from datetime import datetime

class ExportService:
    """Service for exporting account plans to PDF/DOCX"""
    
    def __init__(self):
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=24,
            textColor=HexColor('#1a56db'),
            spaceAfter=30,
            alignment=TA_CENTER
        ))
        
        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=HexColor('#1a56db'),
            spaceBefore=20,
            spaceAfter=12,
            bold=True
        ))
        
        # Body text style
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['BodyText'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=10
        ))
    
    def export_to_pdf(self, plan_text: str, filename: str, company_name: str = "Company"):
        """Export plan to PDF with professional formatting"""
        doc = SimpleDocTemplate(
            filename,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=36
        )
        
        story = []
        
        # Add title
        story.append(Paragraph(f"Account Plan: {company_name}", self.styles['CustomTitle']))
        story.append(Paragraph(
            f"Generated on {datetime.now().strftime('%B %d, %Y')}",
            self.styles['Normal']
        ))
        story.append(Spacer(1, 20))
        
        # Parse and add content
        lines = plan_text.split('\n')
        
        for line in lines:
            line = line.strip()
            
            if not line:
                story.append(Spacer(1, 6))
                continue
            
            # Section headers (## Header)
            if line.startswith('## '):
                header = line[3:]
                story.append(Spacer(1, 12))
                story.append(Paragraph(header, self.styles['SectionHeader']))
                story.append(Spacer(1, 6))
            
            # Main headers (# Header)
            elif line.startswith('# '):
                header = line[2:]
                story.append(Paragraph(header, self.styles['Heading1']))
                story.append(Spacer(1, 12))
            
            # Bullet points
            elif line.startswith('- ') or line.startswith('* '):
                bullet_text = line[2:]
                story.append(Paragraph(f"• {bullet_text}", self.styles['CustomBody']))
            
            # Numbered lists
            elif re.match(r'^\d+\.', line):
                story.append(Paragraph(line, self.styles['CustomBody']))
            
            # Bold text
            elif line.startswith('**') and line.endswith('**'):
                text = line[2:-2]
                story.append(Paragraph(f"<b>{text}</b>", self.styles['CustomBody']))
            
            # Regular paragraphs
            else:
                # Convert markdown bold to HTML
                line = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', line)
                # Convert markdown italic to HTML
                line = re.sub(r'\*(.*?)\*', r'<i>\1</i>', line)
                story.append(Paragraph(line, self.styles['CustomBody']))
        
        # Build PDF
        doc.build(story)
        return filename
    
    def export_to_docx(self, plan_text: str, filename: str, company_name: str = "Company"):
        """Export plan to Word document with professional formatting"""
        doc = Document()
        
        # Set document margins
        sections = doc.sections
        for section in sections:
            section.top_margin = Inches(1)
            section.bottom_margin = Inches(1)
            section.left_margin = Inches(1)
            section.right_margin = Inches(1)
        
        # Add title
        title = doc.add_heading(f'Account Plan: {company_name}', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title.runs[0]
        title_run.font.color.rgb = RGBColor(26, 86, 219)  # Blue color
        
        # Add date
        date_para = doc.add_paragraph(f"Generated on {datetime.now().strftime('%B %d, %Y')}")
        date_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        date_para.runs[0].font.size = Pt(10)
        date_para.runs[0].font.color.rgb = RGBColor(128, 128, 128)
        
        doc.add_paragraph()  # Empty line
        
        # Parse and add content
        lines = plan_text.split('\n')
        
        for line in lines:
            line = line.strip()
            
            if not line:
                continue
            
            # Section headers (## Header)
            if line.startswith('## '):
                header = line[3:]
                heading = doc.add_heading(header, level=2)
                heading_run = heading.runs[0]
                heading_run.font.color.rgb = RGBColor(26, 86, 219)
            
            # Main headers (# Header)
            elif line.startswith('# '):
                header = line[2:]
                heading = doc.add_heading(header, level=1)
                heading_run = heading.runs[0]
                heading_run.font.color.rgb = RGBColor(26, 86, 219)
            
            # Bullet points
            elif line.startswith('- ') or line.startswith('* '):
                bullet_text = line[2:]
                doc.add_paragraph(bullet_text, style='List Bullet')
            
            # Numbered lists
            elif re.match(r'^\d+\.', line):
                doc.add_paragraph(line[line.index('.')+1:].strip(), style='List Number')
            
            # Regular paragraphs
            else:
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
                
                # Parse markdown formatting
                parts = self._parse_markdown(line)
                for text, bold, italic in parts:
                    run = p.add_run(text)
                    if bold:
                        run.bold = True
                    if italic:
                        run.italic = True
        
        # Save
        doc.save(filename)
        return filename
    
    def _parse_markdown(self, text: str):
        """Parse markdown bold/italic formatting"""
        parts = []
        current_pos = 0
        
        # Find all bold (**text**) and italic (*text*) patterns
        bold_pattern = r'\*\*(.*?)\*\*'
        italic_pattern = r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)'
        
        # First handle bold
        for match in re.finditer(bold_pattern, text):
            # Add text before match
            if match.start() > current_pos:
                parts.append((text[current_pos:match.start()], False, False))
            # Add bold text
            parts.append((match.group(1), True, False))
            current_pos = match.end()
        
        # Add remaining text
        if current_pos < len(text):
            remaining = text[current_pos:]
            # Now handle italic in remaining text
            italic_current = 0
            for match in re.finditer(italic_pattern, remaining):
                if match.start() > italic_current:
                    parts.append((remaining[italic_current:match.start()], False, False))
                parts.append((match.group(1), False, True))
                italic_current = match.end()
            if italic_current < len(remaining):
                parts.append((remaining[italic_current:], False, False))
        
        # If no formatting found, return plain text
        if not parts:
            parts.append((text, False, False))
        
        return parts
    
    def export_to_markdown(self, plan_text: str, filename: str, company_name: str = "Company"):
        """Export plan to Markdown file (already in markdown format)"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"# Account Plan: {company_name}\n\n")
            f.write(f"*Generated on {datetime.now().strftime('%B %d, %Y')}*\n\n")
            f.write("---\n\n")
            f.write(plan_text)
        
        return filename