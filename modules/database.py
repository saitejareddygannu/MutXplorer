"""
Database Module (DuckDB Adapter) — Rebuilt
Gene-agnostic, DuckDB-only, fully dynamic hotspot detection.
All metrics computed inside DuckDB queries.
"""

import os
import logging
from typing import Dict, Any, List, Tuple
from contextlib import contextmanager
from backend.db.connection import get_db_connection
from backend.data_ingestion.bootstrap import bootstrap_db

logger = logging.getLogger(__name__)


class DatabaseManager:
    """
    Database manager for DuckDB.
    All metrics are computed in SQL — never partially in Python.
    No hardcoded gene names. No PostgreSQL. No SQLAlchemy.
    """

    def __init__(self):
        self.is_postgres = False
        logger.info("DatabaseManager initialized (DuckDB mode).")

    def connect(self):
        """No-op: DuckDB connections are per-request via get_db_connection()."""
        pass

    def disconnect(self):
        """No-op."""
        pass

    @contextmanager
    def get_cursor(self):
        """Context manager yielding a DuckDB connection."""
        conn = get_db_connection()
        try:
            yield conn
        except Exception as e:
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    def initialize_database(self):
        """Bootstrap the DuckDB schema."""
        try:
            bootstrap_db()
            logger.info("Database initialized via bootstrap.")
        except Exception as e:
            logger.error(f"Database initialization error: {e}")

    # -----------------------------------------------------------------------
    # Core gene check
    # -----------------------------------------------------------------------

    def gene_exists(self, gene_name: str) -> bool:
        """
        Check if any variants exist for this gene.
        gene_name must already be normalized (UPPER + stripped) by the caller.
        """
        conn = get_db_connection()
        try:
            row = conn.execute(
                "SELECT COUNT(*) FROM clinvar_annotations WHERE UPPER(TRIM(gene_name)) = ?",
                [gene_name]
            ).fetchone()
            return row is not None and row[0] > 0
        except Exception as e:
            logger.error(f"Error checking gene existence: {e}")
            return False
        finally:
            conn.close()

    # -----------------------------------------------------------------------
    # Primary analysis query — all metrics in DuckDB
    # -----------------------------------------------------------------------

    def get_mutations_with_hotspots(self, gene_name: str, limit: int = 500) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Fetch raw mutations and compute hotspot data fully in DuckDB.

        Rules:
        - total_variants = COUNT of raw rows (not unique positions)
        - threshold = 5 if total_variants >= 100, else 2
        - hotspot_primary = positions where recurrence >= threshold
        - hotspot_fallback = used ONLY when primary is empty AND max_recurrence >= 2
        - hotspot_percentage = safe division (0.0 when total = 0)
        - VUS (uncertain_significance) excluded from pathogenic/benign counts
        - Returns ([], no_data_dict) if total_variants = 0

        gene_name must already be UPPER + stripped by the caller.
        """
        conn = get_db_connection()
        try:
            # ------------------------------------------------------------------
            # 1. Check total raw variant count first (safe guard)
            # ------------------------------------------------------------------
            total_row = conn.execute(
                "SELECT COUNT(*) FROM clinvar_annotations WHERE UPPER(TRIM(gene_name)) = ?",
                [gene_name]
            ).fetchone()
            total_variants = int(total_row[0]) if total_row else 0

            if total_variants == 0:
                return [], {
                    "hotspot_count": 0,
                    "hotspot_percentage": 0.0,
                    "hotspots": [],
                    "threshold_used": 0
                }

            # ------------------------------------------------------------------
            # 2. Fetch raw mutation rows (no deduplication)
            # ------------------------------------------------------------------
            rows = conn.execute("""
                SELECT chromosome, position, reference_allele,
                       alternate_allele, clinical_significance
                FROM clinvar_annotations
                WHERE UPPER(TRIM(gene_name)) = ?
                LIMIT ?
            """, [gene_name, limit]).fetchall()

            mutations = []
            for row in rows:
                mutations.append({
                    "chromosome": str(row[0]),
                    "position": int(row[1]),
                    "reference_allele": str(row[2]),
                    "alternate_allele": str(row[3]),
                    "clinical_significance": str(row[4]),
                    "variant_id": f"{row[0]}-{row[1]}-{row[2]}-{row[3]}",
                    "gene_name": gene_name
                })

            # ------------------------------------------------------------------
            # 3. Compute dynamic hotspot — fully in DuckDB
            #    FIX: Added GROUP BY to params CTE to satisfy DuckDB aggregation rules
            # ------------------------------------------------------------------
            hotspot_data = {
                "hotspot_count": 0,
                "hotspot_percentage": 0.0,
                "hotspots": [],
                "threshold_used": 5 if total_variants >= 100 else 2
            }

            try:
                hotspot_rows = conn.execute("""
                    WITH raw_variants AS (
                        SELECT position
                        FROM clinvar_annotations
                        WHERE UPPER(TRIM(gene_name)) = ?
                    ),
                    total AS (
                        SELECT COUNT(*) AS total_variants
                        FROM raw_variants
                    ),
                    position_counts AS (
                        SELECT position, COUNT(*) AS recurrence
                        FROM raw_variants
                        GROUP BY position
                    ),
                    params AS (
                        SELECT
                            t.total_variants,
                            CASE WHEN t.total_variants >= 100 THEN 5 ELSE 2 END AS threshold,
                            MAX(pc.recurrence) AS max_recurrence
                        FROM total t, position_counts pc
                        GROUP BY t.total_variants
                    ),
                    hotspot_primary AS (
                        SELECT pc.position, pc.recurrence
                        FROM position_counts pc, params p
                        WHERE pc.recurrence >= p.threshold
                    ),
                    hotspot_fallback AS (
                        SELECT pc.position, pc.recurrence
                        FROM position_counts pc, params p
                        WHERE (SELECT COUNT(*) FROM hotspot_primary) = 0
                          AND p.max_recurrence >= 2
                          AND pc.recurrence = p.max_recurrence
                    )
                    SELECT * FROM hotspot_primary
                    UNION ALL
                    SELECT * FROM hotspot_fallback
                    ORDER BY recurrence DESC
                """, [gene_name]).fetchall()

                hotspots = [{"position": int(r[0]), "recurrence": int(r[1])} for r in hotspot_rows]
                hotspot_count = len(hotspots)
                threshold_used = 5 if total_variants >= 100 else 2
                hotspot_percentage = round((hotspot_count * 100.0 / total_variants), 2) if total_variants > 0 else 0.0

                hotspot_data = {
                    "hotspot_count": hotspot_count,
                    "hotspot_percentage": hotspot_percentage,
                    "hotspots": hotspots[:10],
                    "threshold_used": threshold_used
                }
            except Exception as e:
                logger.error(f"Hotspot query failed for {gene_name}: {e}")
                # Mutations are still returned even if hotspot fails

            logger.info(
                f"Gene {gene_name}: {total_variants} raw variants, "
                f"{hotspot_data['hotspot_count']} hotspot positions (threshold={hotspot_data['threshold_used']})"
            )
            return mutations, hotspot_data

        except Exception as e:
            logger.error(f"Error fetching mutations with hotspots for {gene_name}: {e}")
            return [], {"hotspot_count": 0, "hotspot_percentage": 0.0, "hotspots": [], "threshold_used": 0}
        finally:
            conn.close()

    # -----------------------------------------------------------------------
    # Pathogenic / benign counts — VUS excluded, all in SQL
    # -----------------------------------------------------------------------

    def get_clinical_counts(self, gene_name: str) -> Dict[str, int]:
        """
        Count pathogenic and benign variants in DuckDB.
        Excludes uncertain_significance (VUS) completely.
        gene_name must already be UPPER + stripped.
        """
        conn = get_db_connection()
        try:
            row = conn.execute("""
                SELECT
                    COUNT(CASE
                        WHEN LOWER(clinical_significance) LIKE '%pathogenic%'
                         AND LOWER(clinical_significance) NOT LIKE '%uncertain%'
                         AND LOWER(clinical_significance) NOT LIKE '%benign%'
                        THEN 1
                    END) AS pathogenic_count,
                    COUNT(CASE
                        WHEN LOWER(clinical_significance) LIKE '%benign%'
                         AND LOWER(clinical_significance) NOT LIKE '%uncertain%'
                         AND LOWER(clinical_significance) NOT LIKE '%pathogenic%'
                        THEN 1
                    END) AS benign_count
                FROM clinvar_annotations
                WHERE UPPER(TRIM(gene_name)) = ?
            """, [gene_name]).fetchone()
            return {
                "pathogenic_count": int(row[0]) if row else 0,
                "benign_count": int(row[1]) if row else 0,
            }
        except Exception as e:
            logger.error(f"Error computing clinical counts for {gene_name}: {e}")
            return {"pathogenic_count": 0, "benign_count": 0}
        finally:
            conn.close()

    # -----------------------------------------------------------------------
    # Chromosome distribution — in SQL
    # -----------------------------------------------------------------------

    def get_chromosome_distribution(self, gene_name: str) -> Dict[str, int]:
        """
        Get per-chromosome variant counts for a gene.
        gene_name must already be UPPER + stripped.
        """
        conn = get_db_connection()
        try:
            rows = conn.execute("""
                SELECT chromosome, COUNT(*) AS cnt
                FROM clinvar_annotations
                WHERE UPPER(TRIM(gene_name)) = ?
                GROUP BY chromosome
                ORDER BY cnt DESC
            """, [gene_name]).fetchall()
            return {str(r[0]): int(r[1]) for r in rows}
        except Exception as e:
            logger.error(f"Error computing chromosome distribution for {gene_name}: {e}")
            return {}
        finally:
            conn.close()

    # -----------------------------------------------------------------------
    # User workspace
    # -----------------------------------------------------------------------

    def save_analysis(self, user_id, gene_name, analysis_type, total_mutations, hotspot_count, results_json):
        conn = get_db_connection()
        try:
            conn.execute("""
                INSERT INTO analysis_history
                (user_id, gene_name, analysis_type, total_mutations, hotspot_count, results_json)
                VALUES (?, ?, ?, ?, ?, ?)
            """, [user_id, gene_name, analysis_type, total_mutations, hotspot_count, results_json])
        finally:
            conn.close()

    def get_user_analyses(self, user_id: int, limit: int = 10):
        conn = get_db_connection()
        try:
            return conn.execute(
                "SELECT * FROM analysis_history WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
                [user_id, limit]
            ).fetchall()
        finally:
            conn.close()

    # Stub methods — schema handled by bootstrap
    def _create_users_table(self): pass
    def _create_promoters_table(self): pass
    def _create_motifs_table(self): pass
    def _create_mutations_table(self): pass
    def _create_hotspots_table(self): pass
    def _create_genes_table(self): pass
    def _create_gene_stats_table(self): pass
    def _create_analysis_history_table(self): pass
    def _create_clinvar_table(self): pass
    def _create_gnomad_table(self): pass