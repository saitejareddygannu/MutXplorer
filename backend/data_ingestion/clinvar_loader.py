import logging
import gzip
from typing import List, Dict
from sqlalchemy.orm import Session
from backend.db.models import ClinVarAnnotation
from backend.db.postgres import SessionLocal

logger = logging.getLogger(__name__)

class ClinVarLoader:
    """
    Loader for ClinVar VCF data.
    Strictly parses real VCF files into the ClinVarAnnotation table.
    """
    
    def __init__(self, db: Session = None):
        self.db = db or SessionLocal()

    def parse_vcf_line(self, line: str) -> Dict:
        """Parse a single VCF line into a dictionary matching the model."""
        if line.startswith("#"):
            return None
            
        parts = line.strip().split('\t')
        if len(parts) < 8:
            return None
            
        chrom = parts[0]
        pos = int(parts[1])
        ref = parts[3]
        alt = parts[4]
        info = parts[7]
        
        # Extract CLNSIG and gene info from INFO field
        info_dict = {}
        for item in info.split(';'):
            if '=' in item:
                k, v = item.split('=', 1)
                info_dict[k] = v
                
        clnsig = info_dict.get('CLNSIG', 'Unknown')
        gene_info = info_dict.get('GENEINFO', '')
        variant_id = parts[2]
        
        gene_name = gene_info.split(':')[0] if gene_info else None
        
        return {
            'chromosome': chrom,
            'position': pos,
            'reference_allele': ref,
            'alternate_allele': alt,
            'clinical_significance': clnsig,
            'gene_name': gene_name,
            'variant_id': variant_id,
            'review_status': info_dict.get('CLNREVSTAT', 'no_assertion')
        }

    def ingest_vcf(self, file_path: str):
        """
        Ingests a ClinVar VCF file into the database.
        Supports .vcf and .vcf.gz
        """
        logger.info(f"Starting ingestion of ClinVar file: {file_path}")
        
        try:
            open_func = gzip.open if file_path.endswith('.gz') else open
            mode = 'rt' if file_path.endswith('.gz') else 'r'
            
            bulk_buffer = []
            BATCH_SIZE = 1000
            
            with open_func(file_path, mode) as f:
                for line in f:
                    data = self.parse_vcf_line(line)
                    if data:
                        bulk_buffer.append(ClinVarAnnotation(**data))
                        
                    if len(bulk_buffer) >= BATCH_SIZE:
                        self.db.add_all(bulk_buffer)
                        self.db.commit()
                        bulk_buffer = []
                        
                if bulk_buffer:
                    self.db.add_all(bulk_buffer)
                    self.db.commit()
                    
            logger.info("ClinVar ingestion completed successfully.")
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error during ClinVar ingestion: {str(e)}")
            raise
        finally:
            self.db.close()
