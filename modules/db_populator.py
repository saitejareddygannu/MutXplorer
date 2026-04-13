"""
Database Population Module
Downloads and processes data from public databases (ClinVar, gnomAD, COSMIC)
"""

import os
import gzip
import logging
import requests
import time
import json
from typing import Optional, Dict, Any, List
from tqdm import tqdm
from modules.database import DatabaseManager

logger = logging.getLogger(__name__)


class DBPopulator:
    """
    Handles downloading and populating the database with data from public sources.
    Supports ClinVar, gnomAD, and COSMIC databases.
    """

    def __init__(self, download_path="data/downloads"):
        logger.info("Initializing DBPopulator...")
        self.download_path = download_path
        self.db_manager = DatabaseManager()
        os.makedirs(self.download_path, exist_ok=True)
        logger.info("DBPopulator initialized.")

    def download_file(self, url: str, local_filename: str, retries: int = 3, delay: int = 5) -> Optional[str]:
        """
        Generic file download with retry logic and progress bar
        """
        local_filepath = os.path.join(self.download_path, local_filename)
        
        if os.path.exists(local_filepath):
            logger.info(f"File already exists: {local_filepath}")
            return local_filepath

        logger.info(f"Downloading from {url}...")
        
        for attempt in range(retries):
            try:
                response = requests.get(url, stream=True, timeout=300)
                response.raise_for_status()
                
                total_size = int(response.headers.get('content-length', 0))
                
                with open(local_filepath, 'wb') as f:
                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=local_filename) as pbar:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                            pbar.update(len(chunk))
                
                logger.info(f"Successfully downloaded to {local_filepath}")
                return local_filepath
                
            except Exception as e:
                logger.warning(f"Attempt {attempt + 1} of {retries} failed: {e}")
                if attempt + 1 < retries:
                    logger.info(f"Retrying in {delay} seconds...")
                    time.sleep(delay)
                else:
                    logger.error("All retry attempts failed.")
                    return None

    def download_clinvar(self, assembly: str = "GRCh38") -> Optional[str]:
        """
        Downloads the latest ClinVar VCF file
        """
        if assembly not in ["GRCh37", "GRCh38"]:
            raise ValueError("Assembly must be either GRCh37 or GRCh38")

        url = f"https://ftp.ncbi.nlm.nih.gov/pub/clinvar/vcf_{assembly}/clinvar.vcf.gz"
        return self.download_file(url, "clinvar.vcf.gz")

    def download_gnomad(self, chromosome: str = "chr1", version: str = "v3.1.2") -> Optional[str]:
        """
        Downloads gnomAD VCF file for a specific chromosome
        Note: Full gnomAD is very large (~1TB), so we download by chromosome
        """
        url = f"https://storage.googleapis.com/gcp-public-data--gnomad/release/{version}/vcf/genomes/gnomad.genomes.{version}.sites.{chromosome}.vcf.bgz"
        filename = f"gnomad_{chromosome}.vcf.gz"
        return self.download_file(url, filename)

    def parse_clinvar_vcf(self, vcf_path: str, batch_size: int = 1000) -> None:
        """
        Parse ClinVar VCF and populate database with annotations
        """
        logger.info(f"Parsing ClinVar VCF: {vcf_path}")
        self.db_manager.connect()
        
        try:
            batch = []
            total_processed = 0
            
            with gzip.open(vcf_path, 'rt') as f:
                for line in f:
                    if line.startswith('#'):
                        continue
                    
                    fields = line.strip().split('\t')
                    if len(fields) < 8:
                        continue
                    
                    chrom = fields[0].replace('chr', '')
                    pos = int(fields[1])
                    ref = fields[3]
                    alt = fields[4]
                    info = fields[7]
                    
                    # Parse INFO field for ClinVar-specific data
                    info_dict = {}
                    for item in info.split(';'):
                        if '=' in item:
                            key, value = item.split('=', 1)
                            info_dict[key] = value
                    
                    clinical_sig = info_dict.get('CLNSIG', 'Unknown')
                    review_status = info_dict.get('CLNREVSTAT', 'Unknown')
                    condition = info_dict.get('CLNDN', 'Unknown')
                    gene_name = info_dict.get('GENEINFO', '').split(':')[0] if 'GENEINFO' in info_dict else None
                    variant_id = info_dict.get('CLNVC', '')
                    
                    batch.append((chrom, pos, ref, alt, clinical_sig, review_status, condition, gene_name, variant_id))
                    
                    if len(batch) >= batch_size:
                        self._insert_clinvar_batch(batch)
                        total_processed += len(batch)
                        logger.info(f"Processed {total_processed} ClinVar variants...")
                        batch = []
            
            # Insert remaining batch
            if batch:
                self._insert_clinvar_batch(batch)
                total_processed += len(batch)
            
            logger.info(f"Successfully populated {total_processed} ClinVar annotations")
            
        except Exception as e:
            logger.error(f"Error parsing ClinVar VCF: {str(e)}")
            raise
        finally:
            self.db_manager.disconnect()

    def _insert_clinvar_batch(self, batch: List[tuple]) -> None:
        """Insert batch of ClinVar annotations"""
        cursor = self.db_manager.connection.cursor()
        
        if self.db_manager.is_postgres:
            query = """
            INSERT INTO clinvar_annotations 
            (chromosome, position, reference_allele, alternate_allele, 
             clinical_significance, review_status, condition, gene_name, variant_id)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
            """
        else:
            query = """
            INSERT OR IGNORE INTO clinvar_annotations 
            (chromosome, position, reference_allele, alternate_allele, 
             clinical_significance, review_status, condition, gene_name, variant_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
        
        cursor.executemany(query, batch)
        self.db_manager.connection.commit()

    def parse_gnomad_vcf(self, vcf_path: str, batch_size: int = 1000) -> None:
        """
        Parse gnomAD VCF and populate database with population frequencies
        """
        logger.info(f"Parsing gnomAD VCF: {vcf_path}")
        self.db_manager.connect()
        
        try:
            batch = []
            total_processed = 0
            
            with gzip.open(vcf_path, 'rt') as f:
                for line in f:
                    if line.startswith('#'):
                        continue
                    
                    fields = line.strip().split('\t')
                    if len(fields) < 8:
                        continue
                    
                    chrom = fields[0].replace('chr', '')
                    pos = int(fields[1])
                    ref = fields[3]
                    alt = fields[4]
                    info = fields[7]
                    
                    # Parse INFO field for gnomAD-specific data
                    info_dict = {}
                    for item in info.split(';'):
                        if '=' in item:
                            key, value = item.split('=', 1)
                            info_dict[key] = value
                    
                    af = float(info_dict.get('AF', 0))
                    ac = int(info_dict.get('AC', 0))
                    an = int(info_dict.get('AN', 0))
                    nhomalt = int(info_dict.get('nhomalt', 0))
                    
                    batch.append((chrom, pos, ref, alt, af, ac, an, nhomalt, 'global'))
                    
                    if len(batch) >= batch_size:
                        self._insert_gnomad_batch(batch)
                        total_processed += len(batch)
                        logger.info(f"Processed {total_processed} gnomAD variants...")
                        batch = []
            
            # Insert remaining batch
            if batch:
                self._insert_gnomad_batch(batch)
                total_processed += len(batch)
            
            logger.info(f"Successfully populated {total_processed} gnomAD frequency records")
            
        except Exception as e:
            logger.error(f"Error parsing gnomAD VCF: {str(e)}")
            raise
        finally:
            self.db_manager.disconnect()

    def _insert_gnomad_batch(self, batch: List[tuple]) -> None:
        """Insert batch of gnomAD frequency data"""
        cursor = self.db_manager.connection.cursor()
        
        if self.db_manager.is_postgres:
            query = """
            INSERT INTO gnomad_frequencies 
            (chromosome, position, reference_allele, alternate_allele, 
             allele_frequency, allele_count, allele_number, homozygote_count, population)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT DO NOTHING
            """
        else:
            query = """
            INSERT OR IGNORE INTO gnomad_frequencies 
            (chromosome, position, reference_allele, alternate_allele, 
             allele_frequency, allele_count, allele_number, homozygote_count, population)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
        
        cursor.executemany(query, batch)
        self.db_manager.connection.commit()

    def populate_all(self, assembly: str = "GRCh38"):
        """
        Download and populate all supported databases
        """
        logger.info("Starting full database population...")
        
        # ClinVar
        logger.info("=== Processing ClinVar ===")
        clinvar_path = self.download_clinvar(assembly)
        if clinvar_path:
            self.parse_clinvar_vcf(clinvar_path)
        
        # gnomAD (chromosome 1 as example - full genome would be very large)
        logger.info("=== Processing gnomAD (chr1 sample) ===")
        gnomad_path = self.download_gnomad("chr1")
        if gnomad_path:
            self.parse_gnomad_vcf(gnomad_path)
        
        logger.info("Database population complete!")


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    populator = DBPopulator()
    populator.populate_all()
