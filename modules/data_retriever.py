"""
Data Retriever Module
Connects to Ensembl and NCBI APIs to retrieve genomic data.
"""

import logging
import requests
import os
from Bio import Entrez
from typing import Dict, Any, Optional, List
from functools import lru_cache

logger = logging.getLogger(__name__)

class DataRetriever:
    """
    A class to retrieve genomic data from Ensembl and NCBI.
    """

    def __init__(self, email: str = "your.email@example.com"):
        self.ensembl_server = "http://rest.ensembl.org"
        Entrez.email = os.environ.get("ENTREZ_EMAIL", email)

    @lru_cache(maxsize=128)
    def get_gene_info_from_ensembl(self, gene_symbol: str, species: str = "homo_sapiens") -> Optional[Dict[str, Any]]:
        """
        Retrieves gene information from the Ensembl REST API.

        Args:
            gene_symbol: The official gene symbol (e.g., 'TP53').
            species: The species to search for (e.g., 'homo_sapiens').

        Returns:
            A dictionary containing gene information or None if not found.
        """
        ext = f"/lookup/symbol/{species}/{gene_symbol}?expand=1"
        try:
            logger.info(f"Querying Ensembl for gene: {gene_symbol}")
            response = requests.get(self.ensembl_server + ext, headers={"Content-Type": "application/json"}, timeout=5)
            response.raise_for_status()  # Raise an exception for bad status codes
            data = response.json()
            logger.info(f"Successfully retrieved data from Ensembl for {gene_symbol}.")
            return data
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching data from Ensembl for {gene_symbol}: {e}")
            return None
        except Exception as e:
            logger.error(f"An unexpected error occurred while fetching from Ensembl: {e}")
            return None

    @lru_cache(maxsize=128)
    def get_gene_info_from_ncbi(self, gene_symbol: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves gene information from the NCBI Entrez API.

        Args:
            gene_symbol: The official gene symbol (e.g., 'TP53').

        Returns:
            A dictionary containing gene summary and other info, or None if not found.
        """
        try:
            logger.info(f"Querying NCBI Entrez for gene: {gene_symbol}")
            # Search for the gene ID
            handle = Entrez.esearch(db="gene", term=f"{gene_symbol}[Gene Name] AND human[Organism]")
            record = Entrez.read(handle)
            handle.close()

            if not record["IdList"]:
                logger.warning(f"Gene '{gene_symbol}' not found in NCBI Entrez.")
                return None

            gene_id = record["IdList"][0]

            # Fetch the gene summary
            handle = Entrez.esummary(db="gene", id=gene_id)
            summary_record = Entrez.read(handle)
            handle.close()
            
            if not summary_record or 'DocumentSummarySet' not in summary_record or not summary_record['DocumentSummarySet']['DocumentSummary']:
                 logger.warning(f"Could not retrieve summary for gene ID {gene_id} from NCBI Entrez.")
                 return None

            summary = summary_record['DocumentSummarySet']['DocumentSummary'][0]
            logger.info(f"Successfully retrieved data from NCBI for {gene_symbol}.")
            return dict(summary)

        except Exception as e:
            logger.error(f"An error occurred while fetching data from NCBI: {e}")
            return None

    def get_sequence(self, chromosome: str, start: int, end: int, species: str = "homo_sapiens") -> Optional[str]:
        """
        Retrieves genomic sequence from Ensembl.
        """
        ext = f"/sequence/region/{species}/{chromosome}:{start}..{end}?"
        try:
            response = requests.get(self.ensembl_server + ext, headers={"Content-Type": "application/json"}, timeout=5)
            response.raise_for_status()
            data = response.json()
            return data.get('seq')
        except Exception:
            return None

    def get_variant_consequences(self, chromosome: str, position: int, allele: str, species: str = "homo_sapiens") -> Optional[List[Dict[str, Any]]]:
        """
        Retrieves variant consequences from Ensembl VEP API.
        
        Args:
            chromosome: Chromosome name (e.g., '1', 'X').
            position: Genomic position.
            allele: The alternate allele (e.g., 'A', 'G').
            species: Species name.

        Returns:
            A list of consequences or None if failed.
        """
        # Ensembl VEP endpoint: /vep/:species/region/:region/:allele
        ext = f"/vep/{species}/region/{chromosome}:{position}-{position}/{allele}?"
        
        try:
            response = requests.get(self.ensembl_server + ext, headers={"Content-Type": "application/json"}, timeout=5)
            
            if response.status_code == 400:
                return None
                
            response.raise_for_status()
            data = response.json()
            return data
        except Exception as e:
            logger.warning(f"Failed to fetch VEP data: {e}")
            return None
