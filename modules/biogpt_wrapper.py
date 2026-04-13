"""
BioGPT Wrapper Module
Integrates Microsoft's BioGPT for generating biomedical natural language summaries.
Replaces the heavier BioMedLM.
"""

import os
import logging
from typing import Dict, Any, Optional
import torch

logger = logging.getLogger(__name__)

class BioGPTGenerator:
    """Wrapper for Microsoft BioGPT model"""
    
    def __init__(self, model_name: str = "microsoft/biogpt", use_gpu: bool = True):
        self.model_name = os.getenv('AI_MODEL_NAME', model_name)
        self.model = None
        self.tokenizer = None
        self.device = None
        self.use_gpu = use_gpu
        
        # Enabled by default if environment says so
        self.enabled = os.getenv('USE_AI_SUMMARY', 'false').lower() == 'true'
        
        if self.enabled:
            try:
                self._load_model()
            except Exception as e:
                logger.error(f"Failed to load BioGPT: {e}")
                logger.warning("Falling back to template-based summaries")
                self.enabled = False
    
    def _load_model(self):
        """Load BioGPT model and tokenizer"""
        try:
            from transformers import BioGptForCausalLM, BioGptTokenizer
            
            logger.info(f"Loading BioGPT model: {self.model_name}")
            
            if self.use_gpu and torch.cuda.is_available():
                self.device = torch.device("cuda")
                logger.info("Using GPU for BioGPT")
            else:
                self.device = torch.device("cpu")
                logger.info("Using CPU for BioGPT")
            
            # Load tokenizer
            self.tokenizer = BioGptTokenizer.from_pretrained(
                self.model_name,
                cache_dir=os.getenv('BIOGPT_CACHE_DIR', './models/biogpt_cache')
            )
            
            # Load model
            self.model = BioGptForCausalLM.from_pretrained(
                self.model_name,
                cache_dir=os.getenv('BIOGPT_CACHE_DIR', './models/biogpt_cache')
            ).to(self.device)
            
            self.model.eval()
            logger.info("BioGPT loaded successfully")
            
        except ImportError:
            logger.error("transformers, torch, or sacremoses not installed!")
            raise
        except Exception as e:
            logger.error(f"Error loading BioGPT: {e}")
            raise

    def generate_summary(self, results: Dict[str, Any]) -> str:
        """Generate summary from analysis results"""
        if not self.enabled or self.model is None:
            return self._fallback_template_summary(results)
            
        try:
            prompt = self._construct_prompt(results)
            summary = self._generate_text(prompt)
            return summary
        except Exception as e:
            logger.error(f"BioGPT generation failed: {e}. Using fallback.")
            return self._fallback_template_summary(results)

    def _construct_prompt(self, results: Dict[str, Any]) -> str:
        """
        Construct gene-agnostic biomedical prompt.
        Sends ONLY the structured JSON metrics — no raw SQL, no raw tables,
        no biological information beyond what is present in the metrics dict.
        """
        gene = results.get('gene', 'Unknown')
        total = results.get('total_variants', 0)
        pathogenic = results.get('pathogenic_count', 0)
        benign = results.get('benign_count', 0)
        hotspot_count = results.get('hotspot_count', 0)
        hotspot_pct = results.get('hotspot_percentage', 0.0)
        chrom_dist = results.get('chromosome_distribution', {})
        shap_features = results.get('shap_top_features', [])

        shap_str = ""
        if shap_features:
            feat_parts = [f"{f['name']} ({f['direction']} risk)" for f in shap_features[:3]]
            shap_str = f"SHAP top drivers: {', '.join(feat_parts)}."

        chrom_str = ", ".join([f"chr{k}: {v}" for k, v in list(chrom_dist.items())[:3]])

        prompt = (
            f"Reported summary:\n\n"
            f"Gene: {gene}\n"
            f"Total variants: {total}\n"
            f"Pathogenic: {pathogenic}\n"
            f"Benign: {benign}\n"
            f"Hotspot positions: {hotspot_count}\n"
            f"Hotspot percentage: {hotspot_pct}%\n"
            f"Chromosome distribution: {chrom_str}\n"
            f"{shap_str}\n\n"
            f"Required sections:\n"
            f"1. Mutation burden assessment\n"
            f"2. Pathogenic vs benign burden interpretation\n"
            f"3. Hotspot presence or absence interpretation\n"
            f"4. Biological clustering if hotspot_count > 0\n"
            f"5. SHAP driver interpretation (biological framing)\n"
            f"6. Confidence level based on total_variants\n"
        )

        if total < 20:
            prompt += "7. State limited evidence due to small variant count.\n"

        if hotspot_count == 0:
            prompt += "8. Explicitly explain the lack of statistically significant clustering.\n"

        prompt += "\nProfessional molecular oncology tone. No generic filler. No gene-specific assumptions.\n\nAnalysis:"
        return prompt

    def _generate_text(self, prompt: str, max_length: int = 400) -> str:
        """Generate text with temperature=0.3 for consistent, professional output.
        BioGPT is a causal LM and echoes the prompt — we strip it from the output.
        """
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)

        with torch.no_grad():
            beam_output = self.model.generate(
                **inputs,
                min_length=150,
                max_length=max_length,
                num_beams=5,
                no_repeat_ngram_size=2,
                early_stopping=True,
                temperature=0.3,  # Low temperature for consistent, professional output
                do_sample=True
            )

        full_text = self.tokenizer.decode(beam_output[0], skip_special_tokens=True)

        # BioGPT echoes the prompt — strip it so only the generated analysis is returned.
        # The prompt always ends with the sentinel "\n\nAnalysis:"
        sentinel = "\n\nAnalysis:"
        if sentinel in full_text:
            return full_text.split(sentinel, 1)[1].strip()

        # Fallback: strip the raw prompt string if the sentinel wasn't found
        if full_text.startswith(prompt):
            return full_text[len(prompt):].strip()

        return full_text.strip()

    def _fallback_template_summary(self, results: Dict[str, Any]) -> str:
        """
        Generate a professional, gene-agnostic summary from analysis metrics only.
        No VUS, no average recurrence, no most-recurrent list, no ml_hotspot_count.
        Introduces NO biological information beyond what is in the metrics dict.
        """
        # Support both flat metrics dict (new) and nested legacy format
        gene = results.get('gene') or results.get('gene_info', {}).get('name', 'Unknown Gene')
        summary_stats = results.get('summary', results)  # flat dict fallback

        total = results.get('total_variants', summary_stats.get('total_mutations', 0))
        pathogenic = results.get('pathogenic_count', summary_stats.get('pathogenic_count', 0))
        benign = results.get('benign_count', summary_stats.get('benign_count', 0))
        hotspot_count = results.get('hotspot_count', summary_stats.get('hotspot_count', 0))
        hotspot_pct = results.get('hotspot_percentage', summary_stats.get('hotspot_percentage', 0.0))
        shap_features = results.get('shap_top_features', summary_stats.get('shap_top_features', []))
        chrom_dist = results.get('chromosome_distribution', summary_stats.get('chromosome_distribution', {}))
        data_source = summary_stats.get('data_source', 'dataset')
        
        # --- Handle no-data case ---
        if total == 0:
            return (
                f"**Analysis for {gene}:**\n\n"
                "No variants were found for this gene in the current dataset. "
                "This may indicate the gene is not well-represented in ClinVar, "
                "or the dataset does not contain annotations for this region. "
                "Consider uploading a VCF file for custom analysis."
            )
        
        # --- Mutation Burden Assessment ---
        if total < 20:
            evidence_level = "limited"
            burden_note = (
                f"Analysis is based on **{total} variants** from {data_source}. "
                "Due to the small sample size, clinical interpretations should be made with caution. "
                "Additional data may be needed for robust conclusions."
            )
        elif total < 100:
            evidence_level = "moderate"
            burden_note = (
                f"Analysis is based on **{total} variants** from {data_source}. "
                "This provides a moderate evidence base for clinical interpretation."
            )
        else:
            evidence_level = "substantial"
            burden_note = (
                f"Analysis is based on **{total} variants** from {data_source}. "
                "This substantial dataset provides strong evidence for clinical interpretation."
            )
        
        # --- Clinical Risk Interpretation ---
        if total > 0:
            path_ratio = pathogenic / total
            if path_ratio > 0.3:
                risk_level = "elevated"
                risk_text = (
                    f"The high proportion of pathogenic variants (**{pathogenic}/{total}, "
                    f"{path_ratio*100:.1f}%**) suggests elevated clinical risk. "
                    "Variants in this gene warrant careful clinical evaluation."
                )
            elif path_ratio > 0.1:
                risk_level = "moderate"
                risk_text = (
                    f"The pathogenic variant ratio (**{pathogenic}/{total}, "
                    f"{path_ratio*100:.1f}%**) indicates moderate clinical significance. "
                    "Standard clinical interpretation guidelines apply."
                )
            else:
                risk_level = "low"
                risk_text = (
                    f"The pathogenic variant ratio (**{pathogenic}/{total}, "
                    f"{path_ratio*100:.1f}%**) is relatively low. "
                    "Most variants are benign or of uncertain significance."
                )
        else:
            risk_level = "unknown"
            risk_text = "Clinical risk cannot be assessed without variant data."
        
        # --- Hotspot Analysis ---
        if hotspot_count > 0:
            hotspot_text = (
                f"**Hotspot regions detected:** {hotspot_count} position(s) "
                f"({hotspot_pct:.1f}% of total variants) show statistically significant "
                f"mutation clustering. This indicates regions of concentrated mutational activity, "
                f"which may represent functionally critical domains or mutational hotspots "
                f"under selective pressure."
            )
        else:
            hotspot_text = (
                "**No statistically significant clustering detected.** "
                "Mutations appear diffusely distributed across the gene without clear hotspot regions. "
                "This may indicate a broad mutational spectrum or insufficient recurrence for hotspot detection."
            )
        
        # --- SHAP Explainability ---
        if shap_features:
            shap_parts = []
            for f in shap_features[:3]:
                name = f['name'].replace('_', ' ').title()
                direction = f['direction']
                importance = f['importance']
                shap_parts.append(
                    f"• **{name}** (importance: {importance:.4f}) — {direction} pathogenic classification"
                )
            shap_text = (
                "**Model Drivers (SHAP Analysis):**\n"
                "The top features influencing pathogenic predictions are:\n" +
                "\n".join(shap_parts) +
                "\n\nThese features represent the model's learned patterns and highlight "
                "which variant characteristics most strongly influence classification."
            )
        else:
            shap_text = "SHAP explainability data unavailable for this analysis."
        
        # --- Chromosome Distribution ---
        if chrom_dist:
            chrom_list = [f"chr{k}: {v}" for k, v in sorted(chrom_dist.items(), key=lambda x: -x[1])[:5]]
            chrom_text = f"**Chromosome distribution:** {', '.join(chrom_list)}"
        else:
            chrom_text = "Chromosome distribution data unavailable."

        # --- Zero hotspot explicit note (Section 8) ---
        zero_hotspot_note = ""
        if hotspot_count == 0:
            zero_hotspot_note = (
                "\n### Clustering Assessment\n"
                "No statistically significant mutation clustering was detected. "
                "Mutations appear diffusely distributed across the gene without clear hotspot regions. "
                "This may reflect a broad mutational spectrum or insufficient position-level recurrence."
            )
        
        # --- Assemble Full Summary ---
        sections = [
            f"## Genomic Analysis Report: {gene}\n",
            f"**Evidence Level:** {evidence_level.upper()} | **Clinical Risk:** {risk_level.upper()}\n",
            f"### 1. Mutation Burden\n{burden_note}\n",
            f"### 2. pathogenic vs Benign Burden\n{risk_text}\n",
            f"### 3. Hotspot Analysis\n{hotspot_text}\n",
            f"### 4. SHAP Model Drivers\n{shap_text}\n",
            f"### 5. Genomic Distribution\n{chrom_text}\n",
            zero_hotspot_note,
            f"\n**Confidence Assessment:** Based on {total} variants with {evidence_level} evidence. "
            + ("Interpretation should be made with caution due to limited data." if total < 20 else "")
        ]
        
        return "\n".join(s for s in sections if s)


# Singleton
_biogpt_generator = None

def get_biogpt_generator() -> BioGPTGenerator:
    global _biogpt_generator
    if _biogpt_generator is None:
        _biogpt_generator = BioGPTGenerator()
    return _biogpt_generator
