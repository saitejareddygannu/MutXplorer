from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import plotly.graph_objects as go
import os

# Ensure the output directory exists
UPLOADS_DIR = "uploads"
if not os.path.exists(UPLOADS_DIR):
    os.makedirs(UPLOADS_DIR)

def generate_biomedlm_summary(results: dict) -> str:
    """
    Generates a sophisticated natural language summary using the real BioMedLM model.
    Falls back to template-based summary if BioMedLM is unavailable.
    """
    from modules.biogpt_wrapper import get_biogpt_generator
    
    biogpt = get_biogpt_generator()
    return biogpt.generate_summary(results)

def generate_pdf_report(results: dict) -> str:
    """
    Generates a professional PDF report of the analysis results with tables.
    """
    file_path = os.path.join(UPLOADS_DIR, f"mutxplorer_report_{results.get('gene_info', {}).get('name', 'analysis')}.pdf")
    doc = SimpleDocTemplate(file_path, pagesize=letter)
    elements = []
    styles = getSampleStyleSheet()

    # Title
    elements.append(Paragraph(f"MutXplorer Analysis Report: {results.get('gene_info', {}).get('name', 'Unknown Gene')}", styles['Title']))
    elements.append(Spacer(1, 12))

    # Summary Section
    elements.append(Paragraph("Executive Summary", styles['Heading2']))
    summary_text = generate_biomedlm_summary(results).replace('\\n', '<br/>')
    elements.append(Paragraph(summary_text, styles['Normal']))
    elements.append(Spacer(1, 24))

    # Hotspots Table
    elements.append(Paragraph("Predicted Hotspots", styles['Heading2']))
    
    predictions = results.get('predictions', [])
    mutations = results.get('mutations', []) # The original mutations list
    
    # Combine predictions with mutations
    hotspot_data = [['Chromosome', 'Position', 'Ref', 'Alt', 'Region Type', 'Probability']]
    
    count = 0
    for i, is_hotspot in enumerate(predictions):
        if is_hotspot and i < len(mutations):
            mut = mutations[i]
            # Assuming 'probabilities' is available in results aligned with predictions
            prob = results.get('probabilities', [])[i] if 'probabilities' in results else "N/A"
            prob_str = f"{prob:.3f}" if isinstance(prob, float) else str(prob)
            
            # Helper to get region type (we might not have stored it in mutation dict explicitly in main, so check)
            # If not in mutation dict, we can't easily get it here without re-engineering.
            # We will just show basic info.
            hotspot_data.append([
                mut.get('chromosome', ''),
                str(mut.get('position', '')),
                mut.get('reference_allele', ''),
                mut.get('alternate_allele', ''),
                "Coding" if "missense" in str(mut) else "Non-Coding", # Simplified heuristic for display
                prob_str
            ])
            count += 1
            if count >= 50: # Limit table size
                break
    
    if len(hotspot_data) > 1:
        t = Table(hotspot_data)
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        elements.append(t)
    else:
        elements.append(Paragraph("No hotspots identified.", styles['Normal']))

    doc.build(elements)
    return file_path

def generate_html_dashboard(results: dict) -> str:
    """
    Generates a standalone HTML file of the interactive Plotly visualization.
    """
    file_path = os.path.join(UPLOADS_DIR, "mutxplorer_dashboard.html")
    
    mutations = results.get('mutations', [])
    predictions = results.get('predictions', [])
    
    if not mutations:
        return file_path

    # Extract data for plotting
    positions = [m['position'] for m in mutations]
    qualities = [m.get('quality', 0) or 0 for m in mutations]
    colors_map = ['red' if p else 'blue' for p in predictions]
    
    fig = go.Figure()

    # Add mutations track
    fig.add_trace(go.Scatter(
        x=positions,
        y=qualities,
        mode='markers',
        marker=dict(color=colors_map, size=10),
        text=[f"Pos: {p}<br>Hotspot: {is_h}" for p, is_h in zip(positions, predictions)],
        name='Mutations'
    ))

    fig.update_layout(
        title_text=f"Genomic Landscape: {results.get('gene_info', {}).get('name', 'Region')}",
        xaxis_title_text='Genomic Position',
        yaxis_title_text='Quality Score',
        paper_bgcolor='#F4F4F9',
        plot_bgcolor='white'
    )

    fig.write_html(file_path)
    return file_path