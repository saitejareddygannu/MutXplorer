"""
Output Generator Module
Converts ML results into JSON and plain text summaries
"""

import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class OutputGenerator:
    """
    Generates structured output from ML predictions
    """
    
    def __init__(self):
        self.timestamp = datetime.now().isoformat()
    
    def generate_analysis_output(self, 
                               mutations: List[Dict[str, Any]],
                               predictions: Dict[str, Any],
                               gene_info: Optional[Dict[str, Any]] = None,
                               file_info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Generate complete analysis output
        
        Args:
            mutations: List of mutation dictionaries
            predictions: ML prediction results
            gene_info: Gene information (if gene-based analysis)
            file_info: File information (if VCF-based analysis)
            
        Returns:
            Complete analysis output dictionary
        """
        try:
            output = {
                'metadata': self._generate_metadata(gene_info, file_info),
                'summary': self._generate_summary(mutations, predictions),
                'mutations': self._process_mutations(mutations, predictions),
                'hotspots': self._identify_hotspots(mutations, predictions),
                'regions': self._analyze_regions(mutations),
                'visualization_data': self._prepare_visualization_data(mutations, predictions),
                'recommendations': self._generate_recommendations(mutations, predictions)
            }
            
            logger.info("Generated complete analysis output")
            return output
            
        except Exception as e:
            logger.error(f"Error generating analysis output: {str(e)}")
            return {'error': str(e)}
    
    def _generate_metadata(self, gene_info: Optional[Dict[str, Any]], 
                          file_info: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate metadata section"""
        metadata = {
            'timestamp': self.timestamp,
            'analysis_type': 'gene_analysis' if gene_info else 'vcf_analysis',
            'version': '1.0.0'
        }
        
        if gene_info:
            metadata.update({
                'gene_name': gene_info.get('gene_name'),
                'chromosome': gene_info.get('chromosome'),
                'gene_start': gene_info.get('start_position'),
                'gene_end': gene_info.get('end_position'),
                'strand': gene_info.get('strand')
            })
        
        if file_info:
            metadata.update({
                'file_path': file_info.get('filepath'),
                'total_variants': file_info.get('total_variants', 0),
                'samples': file_info.get('samples', [])
            })
        
        return metadata
    
    def _generate_summary(self, mutations: List[Dict[str, Any]], 
                         predictions: Dict[str, Any]) -> Dict[str, Any]:
        """Generate summary statistics"""
        total_mutations = len(mutations)
        hotspot_count = predictions.get('hotspot_count', 0)
        hotspot_percentage = predictions.get('hotspot_percentage', 0)
        
        # Count mutations by type
        mutation_types = {}
        region_types = {}
        
        for mutation in mutations:
            mut_type = mutation.get('mutation_type', 'unknown')
            region_type = mutation.get('region_type', 'unknown')
            
            mutation_types[mut_type] = mutation_types.get(mut_type, 0) + 1
            region_types[region_type] = region_types.get(region_type, 0) + 1
        
        return {
            'total_mutations': total_mutations,
            'hotspot_mutations': hotspot_count,
            'hotspot_percentage': round(hotspot_percentage, 2),
            'mutation_type_distribution': mutation_types,
            'region_distribution': region_types,
            'model_used': predictions.get('model_used', 'unknown'),
            'confidence_score': self._calculate_confidence_score(predictions)
        }
    
    def _process_mutations(self, mutations: List[Dict[str, Any]], 
                          predictions: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Process mutations with predictions"""
        processed_mutations = []
        pred_list = predictions.get('predictions', [])
        prob_list = predictions.get('probabilities', [])
        
        for i, mutation in enumerate(mutations):
            processed_mutation = {
                'id': mutation.get('mutation_id', f"mut_{i}"),
                'chromosome': mutation.get('chromosome'),
                'position': mutation.get('position'),
                'reference_allele': mutation.get('reference_allele'),
                'alternate_allele': mutation.get('alternate_allele'),
                'mutation_type': mutation.get('mutation_type'),
                'region_type': mutation.get('region_type'),
                'quality_score': mutation.get('quality_score'),
                'allele_frequency': mutation.get('allele_frequency'),
                'is_hotspot': pred_list[i] if i < len(pred_list) else False,
                'hotspot_probability': prob_list[i] if i < len(prob_list) else 0.0,
                'distance_to_tss': mutation.get('distance_to_tss'),
                'conservation_score': mutation.get('conservation_score'),
                'tfbs_disrupted': mutation.get('tfbs_disrupted', False)
            }
            processed_mutations.append(processed_mutation)
        
        return processed_mutations
    
    def _identify_hotspots(self, mutations: List[Dict[str, Any]], 
                          predictions: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify and characterize hotspots"""
        hotspots = []
        pred_list = predictions.get('predictions', [])
        prob_list = predictions.get('probabilities', [])
        
        # Group mutations by chromosome and region
        hotspot_regions = {}
        
        for i, mutation in enumerate(mutations):
            if i < len(pred_list) and pred_list[i] == 1:  # Is hotspot
                chrom = mutation.get('chromosome')
                region = mutation.get('region_type', 'unknown')
                key = f"{chrom}_{region}"
                
                if key not in hotspot_regions:
                    hotspot_regions[key] = {
                        'chromosome': chrom,
                        'region_type': region,
                        'mutations': [],
                        'positions': [],
                        'avg_probability': 0
                    }
                
                hotspot_regions[key]['mutations'].append(mutation)
                hotspot_regions[key]['positions'].append(mutation.get('position', 0))
                hotspot_regions[key]['avg_probability'] += prob_list[i] if i < len(prob_list) else 0
        
        # Calculate hotspot characteristics
        for key, region_data in hotspot_regions.items():
            positions = region_data['positions']
            if positions:
                hotspot = {
                    'chromosome': region_data['chromosome'],
                    'region_type': region_data['region_type'],
                    'start_position': min(positions),
                    'end_position': max(positions),
                    'mutation_count': len(positions),
                    'avg_probability': region_data['avg_probability'] / len(positions),
                    'mutations': region_data['mutations']
                }
                hotspots.append(hotspot)
        
        return hotspots
    
    def _analyze_regions(self, mutations: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze mutations by genomic regions"""
        region_analysis = {
            'promoter': {'count': 0, 'mutations': []},
            'coding': {'count': 0, 'mutations': []},
            'terminator': {'count': 0, 'mutations': []},
            'intron': {'count': 0, 'mutations': []},
            'utr': {'count': 0, 'mutations': []}
        }
        
        for mutation in mutations:
            region = mutation.get('region_type', 'unknown')
            if region in region_analysis:
                region_analysis[region]['count'] += 1
                region_analysis[region]['mutations'].append(mutation)
        
        return region_analysis
    
    def _prepare_visualization_data(self, mutations: List[Dict[str, Any]], 
                                   predictions: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare data for visualization"""
        pred_list = predictions.get('predictions', [])
        prob_list = predictions.get('probabilities', [])
        
        # Prepare data for hotspot map
        hotspot_data = []
        for i, mutation in enumerate(mutations):
            if i < len(pred_list):
                hotspot_data.append({
                    'x': mutation.get('position', 0),
                    'y': prob_list[i] if i < len(prob_list) else 0,
                    'chromosome': mutation.get('chromosome'),
                    'region': mutation.get('region_type'),
                    'is_hotspot': bool(pred_list[i]),
                    'mutation_type': mutation.get('mutation_type')
                })
        
        # Prepare data for region distribution
        region_counts = {}
        for mutation in mutations:
            region = mutation.get('region_type', 'unknown')
            region_counts[region] = region_counts.get(region, 0) + 1
        
        return {
            'hotspot_map': hotspot_data,
            'region_distribution': region_counts,
            'mutation_types': [m.get('mutation_type', 'unknown') for m in mutations],
            'probabilities': prob_list
        }
    
    def _generate_recommendations(self, mutations: List[Dict[str, Any]], 
                                 predictions: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        hotspot_count = predictions.get('hotspot_count', 0)
        total_mutations = len(mutations)
        
        if hotspot_count > 0:
            recommendations.append(f"Found {hotspot_count} potential mutation hotspots that require further investigation.")
        
        # Check for promoter mutations
        promoter_mutations = [m for m in mutations if m.get('region_type') == 'promoter']
        if promoter_mutations:
            recommendations.append(f"Detected {len(promoter_mutations)} mutations in promoter regions that may affect gene expression.")
        
        # Check for high-confidence hotspots
        high_conf_hotspots = 0
        prob_list = predictions.get('probabilities', [])
        for prob in prob_list:
            if prob > 0.8:
                high_conf_hotspots += 1
        
        if high_conf_hotspots > 0:
            recommendations.append(f"Identified {high_conf_hotspots} high-confidence hotspots (probability > 0.8) for priority analysis.")
        
        # Check for TFBS disruptions
        tfbs_disrupted = [m for m in mutations if m.get('tfbs_disrupted', False)]
        if tfbs_disrupted:
            recommendations.append(f"Found {len(tfbs_disrupted)} mutations that may disrupt transcription factor binding sites.")
        
        if not recommendations:
            recommendations.append("No significant mutation hotspots detected. Continue monitoring for additional variants.")
        
        return recommendations
    
    def _calculate_confidence_score(self, predictions: Dict[str, Any]) -> float:
        """Calculate overall confidence score"""
        prob_list = predictions.get('probabilities', [])
        if not prob_list:
            return 0.0
        
        # Use average probability as confidence score
        return round(sum(prob_list) / len(prob_list), 3)
    
    def generate_plain_text_summary(self, output: Dict[str, Any]) -> str:
        """Generate plain text summary"""
        try:
            summary = output.get('summary', {})
            metadata = output.get('metadata', {})
            recommendations = output.get('recommendations', [])
            
            text = f"""
MUTATION HOTSPOT ANALYSIS REPORT
Generated: {metadata.get('timestamp', 'Unknown')}
Analysis Type: {metadata.get('analysis_type', 'Unknown').replace('_', ' ').title()}

SUMMARY:
- Total Mutations Analyzed: {summary.get('total_mutations', 0)}
- Hotspot Mutations Identified: {summary.get('hotspot_mutations', 0)}
- Hotspot Percentage: {summary.get('hotspot_percentage', 0)}%
- Model Used: {summary.get('model_used', 'Unknown')}
- Confidence Score: {summary.get('confidence_score', 0)}

MUTATION DISTRIBUTION:
"""
            
            # Add mutation type distribution
            mut_dist = summary.get('mutation_type_distribution', {})
            for mut_type, count in mut_dist.items():
                text += f"- {mut_type}: {count} mutations\n"
            
            text += "\nREGION DISTRIBUTION:\n"
            region_dist = summary.get('region_distribution', {})
            for region, count in region_dist.items():
                text += f"- {region}: {count} mutations\n"
            
            text += "\nRECOMMENDATIONS:\n"
            for i, rec in enumerate(recommendations, 1):
                text += f"{i}. {rec}\n"
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"Error generating plain text summary: {str(e)}")
            return "Error generating summary"
    
    def save_output(self, output: Dict[str, Any], filepath: str):
        """Save output to JSON file"""
        try:
            with open(filepath, 'w') as f:
                json.dump(output, f, indent=2, default=str)
            logger.info(f"Output saved to {filepath}")
        except Exception as e:
            logger.error(f"Error saving output: {str(e)}")
            raise