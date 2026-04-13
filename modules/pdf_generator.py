"""
PDF Report Generator Module
Creates comprehensive PDF reports combining ML predictions, SHAP explanations, and BioMedLM summaries
"""

import logging
import os
from datetime import datetime
from typing import Dict, Any, List, Optional
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, Image, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY

logger = logging.getLogger(__name__)


class PDFReportGenerator:
    """
    Generates comprehensive PDF reports for genomic analysis results
    """
    
    def __init__(self, output_dir: str = "static/reports"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()
        logger.info(f"PDF Report Generator initialized with output directory: {output_dir}")
    
    def _setup_custom_styles(self):
        """Setup custom paragraph styles"""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1e40af'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        ))
        
        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#3b82f6'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        ))
        
        # Subsection style
        self.styles.add(ParagraphStyle(
            name='SubSection',
            parent=self.styles['Heading3'],
            fontSize=13,
            textColor=colors.HexColor('#6b7280'),
            spaceAfter=8,
            fontName='Helvetica-Bold'
        ))
        
        # Body text style
        self.styles.add(ParagraphStyle(
            name='CustomBody',
            parent=self.styles['BodyText'],
            fontSize=11,
            alignment=TA_JUSTIFY,
            spaceAfter=12
        ))
    
    def generate_report(self, analysis_data: Dict[str, Any], shap_plots: Optional[Dict[str, str]] = None,
                       gene_name: str = "Unknown") -> str:
        """
        Generate comprehensive PDF report
        
        Args:
            analysis_data: Dictionary containing analysis results
            shap_plots: Dictionary of SHAP plot file paths
            gene_name: Name of analyzed gene
        
        Returns:
            Path to generated PDF file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"analysis_report_{gene_name}_{timestamp}.pdf"
        filepath = os.path.join(self.output_dir, filename)
        
        # Create PDF document
        doc = SimpleDocTemplate(filepath, pagesize=letter,
                              rightMargin=72, leftMargin=72,
                              topMargin=72, bottomMargin=18)
        
        # Container for PDF elements
        story = []
        
        # Add content sections
        story.extend(self._create_title_page(gene_name, analysis_data))
        story.append(PageBreak())
        
        story.extend(self._create_summary_section(analysis_data))
        story.append(Spacer(1, 0.2*inch))
        
        story.extend(self._create_statistics_section(analysis_data))
        story.append(Spacer(1, 0.2*inch))
        
        story.extend(self._create_biomedlm_section(analysis_data))
        story.append(Spacer(1, 0.2*inch))
        
        if shap_plots:
            story.extend(self._create_shap_section(shap_plots))
            story.append(PageBreak())
        
        story.extend(self._create_variants_table(analysis_data))
        
        # Build PDF
        doc.build(story)
        logger.info(f"Generated PDF report: {filepath}")
        return filepath
    
    def _create_title_page(self, gene_name: str, analysis_data: Dict[str, Any]) -> List:
        """Create title page"""
        elements = []
        
        # Title
        title = Paragraph(f"MutXplorer Analysis Report", self.styles['CustomTitle'])
        elements.append(title)
        elements.append(Spacer(1, 0.3*inch))
        
        # Gene name
        gene_para = Paragraph(f"<b>Gene:</b> {gene_name}", self.styles['CustomBody'])
        elements.append(gene_para)
        elements.append(Spacer(1, 0.1*inch))
        
        # Date
        date_para = Paragraph(f"<b>Report Generated:</b> {datetime.now().strftime('%B %d, %Y at %H:%M')}", 
                             self.styles['CustomBody'])
        elements.append(date_para)
        elements.append(Spacer(1, 0.3*inch))
        
        # Gene info
        gene_info = analysis_data.get('gene_info', {})
        if gene_info:
            info_text = f"""
            <b>Chromosome:</b> {gene_info.get('chromosome', 'N/A')}<br/>
            <b>Location:</b> {gene_info.get('start', 'N/A')} - {gene_info.get('end', 'N/A')}<br/>
            <b>Strand:</b> {gene_info.get('strand', 'N/A')}<br/>
            <b>Description:</b> {gene_info.get('description', 'N/A')}
            """
            elements.append(Paragraph(info_text, self.styles['CustomBody']))
        
        return elements
    
    def _create_summary_section(self, analysis_data: Dict[str, Any]) -> List:
        """Create executive summary section"""
        elements = []
        
        elements.append(Paragraph("Executive Summary", self.styles['SectionHeader']))
        
        summary = analysis_data.get('summary', {})
        total_mutations = summary.get('total_mutations', 0)
        hotspot_count = summary.get('hotspot_count', 0)
        hotspot_percentage = (hotspot_count / total_mutations * 100) if total_mutations > 0 else 0
        
        summary_text = f"""
        This report presents the results of mutation hotspot analysis performed using MutXplorer's 
        hybrid ensemble machine learning model (Random Forest + XGBoost). The analysis identified 
        <b>{total_mutations}</b> total variants, of which <b>{hotspot_count}</b> ({hotspot_percentage:.1f}%) 
        were predicted as potential mutation hotspots based on their genomic features and functional impact.
        """
        
        elements.append(Paragraph(summary_text, self.styles['CustomBody']))
        
        return elements
    
    def _create_statistics_section(self, analysis_data: Dict[str, Any]) -> List:
        """Create statistics section with table"""
        elements = []
        
        elements.append(Paragraph("Analysis Statistics", self.styles['SectionHeader']))
        
        summary = analysis_data.get('summary', {})
        
        # Create statistics table
        data = [
            ['Metric', 'Value'],
            ['Total Variants Analyzed', str(summary.get('total_mutations', 0))],
            ['Predicted Hotspots', str(summary.get('hotspot_count', 0))],
            ['Benign Variants', str(summary.get('total_mutations', 0) - summary.get('hotspot_count', 0))],
            ['Hotspot Percentage', f"{(summary.get('hotspot_count', 0) / max(summary.get('total_mutations', 1), 1) * 100):.2f}%"]
        ]
        
        table = Table(data, colWidths=[3*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
        ]))
        
        elements.append(table)
        
        return elements
    
    def _create_biomedlm_section(self, analysis_data: Dict[str, Any]) -> List:
        """Create AI-generated summary section"""
        elements = []
        
        elements.append(Paragraph("AI-Generated Analysis Summary", self.styles['SectionHeader']))
        
        biomed_summary = analysis_data.get('biomed_summary', 'No summary available.')
        
        elements.append(Paragraph(biomed_summary, self.styles['CustomBody']))
        
        return elements
    
    def _create_shap_section(self, shap_plots: Dict[str, str]) -> List:
        """Create SHAP explanation section with plots"""
        elements = []
        
        elements.append(Paragraph("Model Interpretability (SHAP Analysis)", self.styles['SectionHeader']))
        
        intro_text = """
        SHAP (SHapley Additive exPlanations) values provide insight into which features 
        contributed most to the model's predictions. The following visualizations show 
        feature importance and their impact on individual predictions.
        """
        elements.append(Paragraph(intro_text, self.styles['CustomBody']))
        elements.append(Spacer(1, 0.2*inch))
        
        # Add SHAP plots
        for plot_name, plot_path in shap_plots.items():
            if plot_path and os.path.exists(plot_path) and plot_path.endswith('.png'):
                try:
                    elements.append(Paragraph(f"{plot_name.replace('_', ' ').title()}", 
                                            self.styles['SubSection']))
                    img = Image(plot_path, width=5*inch, height=4*inch)
                    elements.append(img)
                    elements.append(Spacer(1, 0.2*inch))
                except Exception as e:
                    logger.warning(f"Could not add plot {plot_name}: {str(e)}")
        
        return elements
    
    def _create_variants_table(self, analysis_data: Dict[str, Any]) -> List:
        """Create detailed variants table"""
        elements = []
        
        elements.append(Paragraph("Detailed Variant Information", self.styles['SectionHeader']))
        
        mutations = analysis_data.get('mutations', [])
        predictions = analysis_data.get('predictions', [])
        probabilities = analysis_data.get('probabilities', [])
        
        if not mutations:
            elements.append(Paragraph("No variant data available.", self.styles['CustomBody']))
            return elements
        
        # Create table data
        data = [['Position', 'Ref', 'Alt', 'Quality', 'Prediction', 'Confidence']]
        
        for i, mut in enumerate(mutations[:20]):  # Limit to first 20 for PDF
            pred = predictions[i] if i < len(predictions) else 0
            prob = probabilities[i] if i < len(probabilities) else 0.0
            
            data.append([
                str(mut.get('position', 'N/A')),
                mut.get('reference_allele', 'N/A'),
                mut.get('alternate_allele', 'N/A'),
                f"{mut.get('quality', 0):.1f}",
                'Hotspot' if pred == 1 else 'Benign',
                f"{prob:.3f}"
            ])
        
        table = Table(data, colWidths=[1*inch, 0.7*inch, 0.7*inch, 0.9*inch, 1*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3b82f6')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 9),
        ]))
        
        elements.append(table)
        
        if len(mutations) > 20:
            note = Paragraph(f"<i>Note: Showing first 20 of {len(mutations)} total variants.</i>", 
                           self.styles['CustomBody'])
            elements.append(Spacer(1, 0.1*inch))
            elements.append(note)
        
        return elements


if __name__ == "__main__":
    # Test report generation
    logging.basicConfig(level=logging.INFO)
    
    test_data = {
        'gene_info': {
            'name': 'TP53',
            'chromosome': '17',
            'start': 7661779,
            'end': 7687550,
            'strand': '-1',
            'description': 'Tumor protein p53'
        },
        'summary': {
            'total_mutations': 10,
            'hotspot_count': 3
        },
        'biomed_summary': 'Test analysis summary showing mutation hotspots in TP53.',
        'mutations': [
            {'position': 7673802, 'reference_allele': 'C', 'alternate_allele': 'T', 'quality': 50},
            {'position': 7674230, 'reference_allele': 'G', 'alternate_allele': 'A', 'quality': 60}
        ],
        'predictions': [1, 0],
        'probabilities': [0.85, 0.32]
    }
    
    generator = PDFReportGenerator()
    report_path = generator.generate_report(test_data, gene_name="TP53")
    print(f"Test report generated: {report_path}")
