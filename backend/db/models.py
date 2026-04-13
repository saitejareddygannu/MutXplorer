from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, Text, JSON, DateTime, UniqueConstraint, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    analyses = relationship("AnalysisHistory", back_populates="user")

class Gene(Base):
    __tablename__ = "genes"
    
    id = Column(Integer, primary_key=True, index=True)
    gene_name = Column(String, unique=True, index=True, nullable=False)
    chromosome = Column(String, nullable=False)
    start_position = Column(Integer, nullable=False)
    end_position = Column(Integer, nullable=False)
    strand = Column(String, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Mutation(Base):
    __tablename__ = "mutations"
    
    id = Column(Integer, primary_key=True, index=True)
    gene_name = Column(String, index=True)
    chromosome = Column(String, nullable=False)
    position = Column(Integer, nullable=False)
    reference_allele = Column(String, nullable=False)
    alternate_allele = Column(String, nullable=False)
    
    # ML Features
    quality_score = Column(Float)
    allele_frequency = Column(Float)
    total_depth = Column(Integer)
    
    # Classification
    is_hotspot = Column(Boolean, default=False)
    region_type = Column(String)  # coding, promoter, etc.
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index('idx_mutation_pos', 'chromosome', 'position'),
    )

class ClinVarAnnotation(Base):
    __tablename__ = "clinvar_annotations"
    
    id = Column(Integer, primary_key=True, index=True)
    gene_name = Column(String, index=True)
    chromosome = Column(String, nullable=False)
    position = Column(Integer, nullable=False)
    reference_allele = Column(String, nullable=False)
    alternate_allele = Column(String, nullable=False)
    
    clinical_significance = Column(String)
    review_status = Column(String)
    variant_id = Column(String)
    
    __table_args__ = (
        Index('idx_clinvar_pos_ref_alt', 'chromosome', 'position', 'reference_allele', 'alternate_allele'),
    )

class GnomADFrequency(Base):
    __tablename__ = "gnomad_frequencies"
    
    id = Column(Integer, primary_key=True, index=True)
    chromosome = Column(String, nullable=False)
    position = Column(Integer, nullable=False)
    reference_allele = Column(String, nullable=False)
    alternate_allele = Column(String, nullable=False)
    
    allele_frequency = Column(Float)
    allele_count = Column(Integer)
    allele_number = Column(Integer)
    homozygote_count = Column(Integer)
    population = Column(String) # e.g., 'global', 'afr', 'amr'
    
    __table_args__ = (
        Index('idx_gnomad_lookup', 'chromosome', 'position', 'reference_allele', 'alternate_allele'),
    )

class AnalysisHistory(Base):
    __tablename__ = "analysis_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    gene_name = Column(String)
    analysis_type = Column(String, nullable=False) # 'gene', 'vcf'
    
    total_mutations = Column(Integer)
    hotspot_count = Column(Integer)
    results_json = Column(JSON) # Store full analysis result
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    user = relationship("User", back_populates="analyses")

class CosmicMutation(Base):
    __tablename__ = "cosmic_mutations"
    
    id = Column(Integer, primary_key=True, index=True)
    chromosome = Column(String, nullable=False)
    position = Column(Integer, nullable=False)
    reference_allele = Column(String, nullable=False)
    alternate_allele = Column(String, nullable=False)
    recurrence_count = Column(Integer)
    
    __table_args__ = (
        Index('idx_cosmic_lookup', 'chromosome', 'position', 'reference_allele', 'alternate_allele'),
    )

class ConservationScore(Base):
    __tablename__ = "conservation_scores"
    
    id = Column(Integer, primary_key=True, index=True)
    chromosome = Column(String, nullable=False)
    position = Column(Integer, nullable=False)
    score = Column(Float) # PhastCons
    
    __table_args__ = (
        Index('idx_conservation_lookup', 'chromosome', 'position'),
    )
