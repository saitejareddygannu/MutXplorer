"""
Advanced Visualization Module
D3.js-based genomic track viewer and interactive visualizations
"""

import logging
import json
from typing import Dict, Any, List, Optional
import os

logger = logging.getLogger(__name__)


class GenomicTrackViewer:
    """
    Generates data and HTML for D3.js-based genomic track visualization
    """
    
    def __init__(self, output_dir: str = "static/visualizations"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        logger.info(f"Genomic Track Viewer initialized: {output_dir}")
    
    def generate_track_data(self, gene_info: Dict[str, Any], mutations: List[Dict[str, Any]],
                           predictions: List[int], regulatory_regions: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        Generate data structure for D3.js genomic track visualization
        
        Args:
            gene_info: Gene information (chromosome, start, end, strand)
            mutations: List of mutations with positions
            predictions: Hotspot predictions (0 or 1)
            regulatory_regions: Optional regulatory elements
        
        Returns:
            Dictionary with visualization data
        """
        # Gene track
        gene_track = {
            'type': 'gene',
            'name': gene_info.get('name', 'Unknown'),
            'chromosome': gene_info.get('chromosome', ''),
            'start': gene_info.get('start', 0),
            'end': gene_info.get('end', 0),
            'strand': gene_info.get('strand', '+'),
            'exons': gene_info.get('exons', [])
        }
        
        # Mutation track
        mutation_track = []
        for i, mut in enumerate(mutations):
            pred = predictions[i] if i < len(predictions) else 0
            mutation_track.append({
                'position': mut.get('position', 0),
                'ref': mut.get('reference_allele', ''),
                'alt': mut.get('alternate_allele', ''),
                'quality': mut.get('quality', 0),
                'is_hotspot': bool(pred),
                'type': 'hotspot' if pred else 'benign'
            })
        
        # Regulatory track
        regulatory_track = regulatory_regions if regulatory_regions else []
        
        # Density track (mutation density heatmap)
        density_track = self._calculate_mutation_density(mutations, gene_info)
        
        return {
            'gene': gene_track,
            'mutations': mutation_track,
            'regulatory': regulatory_track,
            'density': density_track,
            'viewport': {
                'chromosome': gene_info.get('chromosome', ''),
                'start': gene_info.get('start', 0),
                'end': gene_info.get('end', 0)
            }
        }
    
    def _calculate_mutation_density(self, mutations: List[Dict], gene_info: Dict[str, Any],
                                   bin_size: int = 1000) -> List[Dict[str, Any]]:
        """Calculate mutation density in bins for heatmap"""
        start = gene_info.get('start', 0)
        end = gene_info.get('end', 0)
        
        if start >= end:
            return []
        
        # Create bins
        bins = []
        for bin_start in range(start, end, bin_size):
            bin_end = min(bin_start + bin_size, end)
            count = sum(1 for mut in mutations 
                       if bin_start <= mut.get('position', 0) < bin_end)
            bins.append({
                'start': bin_start,
                'end': bin_end,
                'count': count,
                'density': count / bin_size * 1000  # mutations per kb
            })
        
        return bins
    
    def generate_html(self, track_data: Dict[str, Any], gene_name: str = "Gene") -> str:
        """
        Generate HTML file with D3.js genomic track visualization
        
        Args:
            track_data: Track data from generate_track_data()
            gene_name: Gene name for title
        
        Returns:
            Path to generated HTML file
        """
        html_template = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Genomic Track Viewer - {gene_name}</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        body {{
            font-family: 'Inter', Arial, sans-serif;
            margin: 20px;
            background: #f9fafb;
        }}
        #container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 1px 3px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #1e40af;
            margin-bottom: 10px;
        }}
        .track {{
            margin: 20px 0;
        }}
        .track-label {{
            font-weight: 600;
            color: #374151;
            margin-bottom: 5px;
        }}
        .gene-track {{
            fill: #3b82f6;
            opacity: 0.7;
        }}
        .exon {{
            fill: #1e40af;
        }}
        .mutation-hotspot {{
            fill: #ef4444;
            stroke: #991b1b;
            stroke-width: 1;
        }}
        .mutation-benign {{
            fill: #3b82f6;
            stroke: #1e40af;
            stroke-width: 1;
        }}
        .regulatory {{
            fill: #10b981;
            opacity: 0.5;
        }}
        .density-bar {{
            fill: #f59e0b;
            opacity: 0.6;
        }}
        .axis {{
            font-size: 12px;
        }}
        .tooltip {{
            position: absolute;
            padding: 10px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            border-radius: 4px;
            pointer-events: none;
            font-size: 12px;
            display: none;
        }}
        .legend {{
            margin-top: 20px;
            display: flex;
            gap: 20px;
            flex-wrap: wrap;
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            gap: 5px;
        }}
        .legend-color {{
            width: 20px;
            height: 20px;
            border-radius: 3px;
        }}
    </style>
</head>
<body>
    <div id="container">
        <h1>Genomic Track Viewer: {gene_name}</h1>
        <p style="color: #6b7280;">Chromosome {track_data['viewport']['chromosome']}: 
           {track_data['viewport']['start']:,} - {track_data['viewport']['end']:,}</p>
        
        <div id="visualization"></div>
        
        <div class="legend">
            <div class="legend-item">
                <div class="legend-color" style="background: #ef4444;"></div>
                <span>Hotspot Mutation</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background: #3b82f6;"></div>
                <span>Benign Mutation</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background: #10b981;"></div>
                <span>Regulatory Region</span>
            </div>
            <div class="legend-item">
                <div class="legend-color" style="background: #f59e0b;"></div>
                <span>Mutation Density</span>
            </div>
        </div>
    </div>
    
    <div class="tooltip" id="tooltip"></div>
    
    <script>
        const data = {json.dumps(track_data, indent=2)};
        
        // Dimensions
        const margin = {{top: 20, right: 30, bottom: 40, left: 60}};
        const width = 1100 - margin.left - margin.right;
        const trackHeight = 60;
        const spacing = 20;
        
        // Create SVG
        const svg = d3.select("#visualization")
            .append("svg")
            .attr("width", width + margin.left + margin.right)
            .attr("height", 400)
            .append("g")
            .attr("transform", `translate(${{margin.left}},${{margin.top}})`);
        
        // Scale
        const xScale = d3.scaleLinear()
            .domain([data.viewport.start, data.viewport.end])
            .range([0, width]);
        
        // Tooltip
        const tooltip = d3.select("#tooltip");
        
        // Gene track
        let yPos = 0;
        svg.append("text")
            .attr("x", 0)
            .attr("y", yPos)
            .attr("class", "track-label")
            .text("Gene Structure");
        
        yPos += 20;
        svg.append("rect")
            .attr("class", "gene-track")
            .attr("x", xScale(data.gene.start))
            .attr("y", yPos)
            .attr("width", xScale(data.gene.end) - xScale(data.gene.start))
            .attr("height", 20);
        
        // Exons (if available)
        if (data.gene.exons && data.gene.exons.length > 0) {{
            svg.selectAll(".exon")
                .data(data.gene.exons)
                .enter()
                .append("rect")
                .attr("class", "exon")
                .attr("x", d => xScale(d.start))
                .attr("y", yPos)
                .attr("width", d => xScale(d.end) - xScale(d.start))
                .attr("height", 20);
        }}
        
        // Mutations track
        yPos += trackHeight;
        svg.append("text")
            .attr("x", 0)
            .attr("y", yPos)
            .attr("class", "track-label")
            .text("Mutations");
        
        yPos += 20;
        svg.selectAll(".mutation")
            .data(data.mutations)
            .enter()
            .append("circle")
            .attr("class", d => d.is_hotspot ? "mutation-hotspot" : "mutation-benign")
            .attr("cx", d => xScale(d.position))
            .attr("cy", yPos + 10)
            .attr("r", 5)
            .on("mouseover", function(event, d) {{
                tooltip.style("display", "block")
                    .html(`
                        <strong>Position:</strong> ${{d.position.toLocaleString()}}<br>
                        <strong>Change:</strong> ${{d.ref}} → ${{d.alt}}<br>
                        <strong>Quality:</strong> ${{d.quality.toFixed(1)}}<br>
                        <strong>Type:</strong> ${{d.type}}
                    `)
                    .style("left", (event.pageX + 10) + "px")
                    .style("top", (event.pageY - 10) + "px");
            }})
            .on("mouseout", function() {{
                tooltip.style("display", "none");
            }});
        
        // Density track
        yPos += trackHeight;
        svg.append("text")
            .attr("x", 0)
            .attr("y", yPos)
            .attr("class", "track-label")
            .text("Mutation Density");
        
        yPos += 20;
        const maxDensity = d3.max(data.density, d => d.density) || 1;
        const densityScale = d3.scaleLinear()
            .domain([0, maxDensity])
            .range([0, 40]);
        
        svg.selectAll(".density-bar")
            .data(data.density)
            .enter()
            .append("rect")
            .attr("class", "density-bar")
            .attr("x", d => xScale(d.start))
            .attr("y", d => yPos + 40 - densityScale(d.density))
            .attr("width", d => Math.max(1, xScale(d.end) - xScale(d.start)))
            .attr("height", d => densityScale(d.density));
        
        // X-axis
        yPos += 60;
        const xAxis = d3.axisBottom(xScale)
            .ticks(10)
            .tickFormat(d => (d / 1000).toFixed(0) + "kb");
        
        svg.append("g")
            .attr("class", "axis")
            .attr("transform", `translate(0,${{yPos}})`)
            .call(xAxis);
    </script>
</body>
</html>
"""
        
        filename = f"genomic_track_{gene_name}.html"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w') as f:
            f.write(html_template)
        
        logger.info(f"Generated genomic track visualization: {filepath}")
        return filepath
