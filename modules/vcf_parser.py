"""
VCF Parser Module — Rebuilt
Fully VCF-agnostic: dynamic column detection, no deduplication,
gene extracted from INFO field when column is absent.
"""

import os
import re
import logging
import gzip
import traceback
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

# Priority order for INFO field gene keys
_INFO_GENE_KEYS = ["GENEINFO", "GENE", "SYMBOL", "HGNC_ID"]

# Column aliases → canonical field names
_CHROM_ALIASES   = {"CHROM", "#CHROM"}
_POS_ALIASES     = {"POS", "POSITION", "START"}
_GENE_ALIASES    = {"GENE", "SYMBOL", "GENE_NAME", "GENENAME", "HGNC"}
_CLNSIG_ALIASES  = {"CLNSIG", "CLINICAL_SIGNIFICANCE", "CLIN_SIG"}
_REF_ALIASES     = {"REF", "REF_ALLELE", "REFERENCE", "REFERENCE_ALLELE"}
_ALT_ALIASES     = {"ALT", "ALT_ALLELE", "ALTERNATE", "ALTERNATE_ALLELE"}


class VCFParser:
    """
    VCF file parser — fully format-agnostic.
    - Detects column layout dynamically from the #CHROM header.
    - Does NOT deduplicate variants by position.
    - Extracts gene from INFO if no gene column is present.
    - Normalizes gene to UPPER().strip().
    """

    def __init__(self):
        self.supported_formats = ["vcf", "vcf.gz"]

    # -----------------------------------------------------------------------
    # Public API
    # -----------------------------------------------------------------------

    def parse_vcf_file(self, filepath: str) -> Dict[str, Any]:
        """
        Parse VCF file and return raw variant rows.
        No deduplication — every row is a distinct observation.
        """
        try:
            if not os.path.exists(filepath):
                raise FileNotFoundError(f"VCF file not found: {filepath}")

            logger.info(f"Parsing VCF: {filepath}")

            metadata = {
                "filepath": filepath,
                "format_version": "VCFv4.2",
                "reference_genome": "unknown",
                "samples": [],
            }
            column_map: Dict[str, int] = {}   # canonical_name → column_index
            mutations: List[Dict[str, Any]] = []

            open_func = gzip.open if filepath.endswith(".gz") else open
            mode = "rt" if filepath.endswith(".gz") else "r"

            with open_func(filepath, mode, errors="replace") as f:
                for line in f:
                    line = line.rstrip("\n\r")

                    # --- Meta-info lines ---
                    if line.startswith("##"):
                        if line.startswith("##fileformat="):
                            metadata["format_version"] = line.split("=", 1)[1]
                        elif line.startswith("##reference="):
                            metadata["reference_genome"] = line.split("=", 1)[1]
                        continue

                    # --- Header line: #CHROM POS ID REF ALT QUAL FILTER INFO [...] ---
                    if line.startswith("#CHROM") or line.startswith("#chrom"):
                        column_map = self._build_column_map(line)
                        # Extract sample names (columns 9+)
                        parts = line.lstrip("#").split("\t")
                        if len(parts) > 9:
                            metadata["samples"] = parts[9:]
                        continue

                    # --- Variant line ---
                    parts = line.split("\t")
                    if len(parts) < 5:
                        continue  # skip malformed lines

                    mutation = self._parse_variant_line(parts, column_map)
                    if mutation:
                        mutations.append(mutation)

            metadata["total_variants"] = len(mutations)
            logger.info(f"Parsed {len(mutations)} raw variants (no dedup) from {filepath}")

            return {
                "metadata": metadata,
                "mutations": mutations,
                "status": "success",
            }

        except Exception as e:
            logger.error(f"Error parsing VCF: {traceback.format_exc()}")
            return {
                "metadata": {"filepath": filepath},
                "mutations": [],
                "status": "error",
                "error": str(e),
            }

    # -----------------------------------------------------------------------
    # Column map builder
    # -----------------------------------------------------------------------

    def _build_column_map(self, header_line: str) -> Dict[str, int]:
        """
        Map canonical field names → column indices from the #CHROM header.
        Dynamic: works for any column order or set of aliases.
        """
        raw_cols = header_line.lstrip("#").split("\t")
        col_map: Dict[str, int] = {}

        for idx, col in enumerate(raw_cols):
            upper = col.strip().upper()

            if upper in _CHROM_ALIASES:
                col_map["chromosome"] = idx
            elif upper in _POS_ALIASES:
                col_map["position"] = idx
            elif upper == "ID":
                col_map["id"] = idx
            elif upper in _REF_ALIASES:
                col_map["reference_allele"] = idx
            elif upper in _ALT_ALIASES:
                col_map["alternate_allele"] = idx
            elif upper == "QUAL":
                col_map["quality"] = idx
            elif upper == "FILTER":
                col_map["filter"] = idx
            elif upper == "INFO":
                col_map["info"] = idx
            elif upper == "FORMAT":
                col_map["format"] = idx
            elif upper in _GENE_ALIASES:
                col_map["gene"] = idx
            elif upper in _CLNSIG_ALIASES:
                col_map["clinical_significance"] = idx

        logger.debug(f"Detected column map: {col_map}")
        return col_map

    # -----------------------------------------------------------------------
    # Variant parser
    # -----------------------------------------------------------------------

    def _parse_variant_line(
        self, parts: List[str], column_map: Dict[str, int]
    ) -> Optional[Dict[str, Any]]:
        """
        Parse a single VCF variant line using the detected column map.
        Falls back to positional VCF standard (CHROM=0, POS=1, REF=3, ALT=4)
        if no header was detected.
        """
        try:
            def get(col: str, default=None):
                idx = column_map.get(col)
                if idx is None or idx >= len(parts):
                    return default
                v = parts[idx].strip()
                return v if v not in (".", "") else default

            # If no column map was built (no header), use standard VCF positions
            if not column_map:
                column_map = {
                    "chromosome": 0, "position": 1, "id": 2,
                    "reference_allele": 3, "alternate_allele": 4,
                    "quality": 5, "filter": 6, "info": 7
                }

            chromosome = get("chromosome", "UNKNOWN")
            raw_pos    = get("position")
            ref        = get("reference_allele", "")
            alt        = get("alternate_allele", "")

            if raw_pos is None:
                return None
            position = int(raw_pos)

            # Parse INFO field into a dict
            raw_info = get("info", "")
            info_dict = self._parse_info_field(raw_info)

            # --- Gene extraction (priority: explicit column > INFO field) ---
            gene = get("gene")
            if not gene:
                gene = self._extract_gene_from_info(info_dict)
            gene = self._normalize_gene(gene)

            # --- Clinical significance ---
            clnsig = get("clinical_significance")
            if not clnsig and "CLNSIG" in info_dict:
                clnsig = info_dict["CLNSIG"]
            clnsig = self._normalize_clnsig(clnsig)

            # --- Allele frequency ---
            af = None
            af_raw = info_dict.get("AF") or info_dict.get("AF_EXAC")
            if af_raw:
                try:
                    af = float(af_raw.split(",")[0])
                except (ValueError, AttributeError):
                    pass

            # --- Read depth ---
            dp = None
            dp_raw = info_dict.get("DP")
            if dp_raw:
                try:
                    dp = int(dp_raw)
                except (ValueError, TypeError):
                    pass

            # --- Mutation type ---
            mutation_type = info_dict.get("CLNVC") or info_dict.get("VT") or self._infer_type(ref, alt)

            mutation = {
                "chromosome": chromosome,
                "position": position,
                "reference_allele": ref,
                "alternate_allele": alt,
                "gene_name": gene,
                "clinical_significance": clnsig,
                "allele_frequency": af,
                "total_depth": dp,
                "mutation_type": mutation_type,
                "info": info_dict,
            }

            return mutation

        except Exception as e:
            logger.debug(f"Skipping malformed VCF line: {e}")
            return None

    # -----------------------------------------------------------------------
    # Helpers
    # -----------------------------------------------------------------------

    def _parse_info_field(self, info_str: str) -> Dict[str, str]:
        """Parse INFO field into key=value dict. Handles flags (no value)."""
        result: Dict[str, str] = {}
        if not info_str or info_str == ".":
            return result
        for item in info_str.split(";"):
            if "=" in item:
                k, v = item.split("=", 1)
                result[k.strip()] = v.strip()
            elif item.strip():
                result[item.strip()] = "true"
        return result

    def _extract_gene_from_info(self, info_dict: Dict[str, str]) -> Optional[str]:
        """
        Extract gene name from INFO dict using priority key list.
        GENEINFO is formatted as GENE:ID, so we take the part before ':'.
        """
        for key in _INFO_GENE_KEYS:
            if key in info_dict:
                value = info_dict[key].split(":")[0].split("|")[0].strip()
                if value:
                    return value
        return None

    def _normalize_gene(self, gene: Optional[str]) -> Optional[str]:
        """Normalize gene name: UPPER + strip. Returns None if blank."""
        if not gene:
            return None
        normalized = gene.strip().upper()
        return normalized if normalized else None

    def _normalize_clnsig(self, clnsig: Optional[str]) -> str:
        """Normalize CLNSIG strings and numeric ClinVar codes to standard labels."""
        if not clnsig:
            return "unknown"
        numeric_map = {
            "0": "uncertain_significance",
            "1": "benign",
            "2": "likely_benign",
            "3": "likely_pathogenic",
            "4": "pathogenic",
            "5": "pathogenic",
        }
        v = clnsig.split(",")[0].strip()
        if v in numeric_map:
            return numeric_map[v]
        # Normalize string variants
        lower = v.lower().replace(" ", "_").replace("/", "_")
        return lower

    def _infer_type(self, ref: str, alt: str) -> str:
        """Simple mutation type inference from REF/ALT lengths."""
        if not ref or not alt:
            return "unknown"
        if len(ref) == 1 and len(alt) == 1:
            return "SNV"
        if len(ref) > len(alt):
            return "deletion"
        if len(alt) > len(ref):
            return "insertion"
        return "complex"

    # -----------------------------------------------------------------------
    # Legacy compatibility
    # -----------------------------------------------------------------------

    def filter_mutations(
        self,
        mutations: List[Dict],
        min_quality: float = 0.0,
        min_depth: int = 0,
        max_allele_frequency: float = 1.0,
    ) -> List[Dict]:
        """Optional post-parse filter. Not used in main pipeline."""
        out = []
        for m in mutations:
            if m.get("quality") is not None and m["quality"] < min_quality:
                continue
            if m.get("total_depth") is not None and m["total_depth"] < min_depth:
                continue
            if m.get("allele_frequency") is not None and m["allele_frequency"] > max_allele_frequency:
                continue
            out.append(m)
        return out

    def get_mutation_summary(self, mutations: List[Dict]) -> Dict[str, Any]:
        """Basic summary stats. Not used in main analysis pipeline."""
        if not mutations:
            return {"total_mutations": 0}
        return {"total_mutations": len(mutations)}