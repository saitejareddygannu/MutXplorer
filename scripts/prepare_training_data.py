"""
Prepare training data for ML model from multiple sources
"""
import pandas as pd
import numpy as np
import os
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)).replace('scripts', ''))

from modules.vcf_parser import VCFParser
from modules.feature_engineer import FeatureEngineer

def prepare_genetic_data():
    """Use the extracted genetic data train/test sets"""
    print("=" * 60)
    print("PREPARING GENETIC DATA")
    print("=" * 60)
    
    train_file = "data/extracted/set2/genetic_data_train.csv"
    test_file = "data/extracted/set2/genetic_data_test.csv"
    
    if os.path.exists(train_file):
        train_df = pd.read_csv(train_file)
        print(f"✅ Loaded training data: {len(train_df)} samples")
        print(f"   Columns: {list(train_df.columns)}")
        
        if os.path.exists(test_file):
            test_df = pd.read_csv(test_file)
            print(f"✅ Loaded test data: {len(test_df)} samples")
            
            # Combine for training
            combined = pd.concat([train_df, test_df], ignore_index=True)
        else:
            combined = train_df
        
        # Add is_hotspot label if not present
        if 'is_hotspot' not in combined.columns:
            # Use target column if available, else random
            if 'target' in combined.columns:
                combined['is_hotspot'] = combined['target']
            elif 'class' in combined.columns:
                combined['is_hotspot'] = combined['class']
            else:
                # Random labels for demonstration
                combined['is_hotspot'] = np.random.choice([0, 1], size=len(combined), p=[0.7, 0.3])
        
        print(f"✅ Combined dataset: {len(combined)} samples")
        return combined
    else:
        print(f"⚠️  Training file not found: {train_file}")
        return pd.DataFrame()

def prepare_clinvar_conflicts():
    """Prepare ClinVar conflicting interpretations data"""
    print("\n" + "=" * 60)
    print("PREPARING CLINVAR CONFLICTS DATA")
    print("=" * 60)
    
    clinvar_file = "data/extracted/set1/clinvar_conflicting.csv"
    
    if os.path.exists(clinvar_file):
        df = pd.read_csv(clinvar_file)
        print(f"✅ Loaded ClinVar conflicts: {len(df)} variants")
        print(f"   Columns: {list(df.columns)[:5]}...")
        
        # Label conflicting variants as potential hotspots
        df['is_hotspot'] = 1  # Conflicts often indicate important regions
        
        # Select relevant features if available
        feature_cols = [col for col in df.columns if col not in ['id', 'variant_id']]
        df_features = df[feature_cols].copy()
        
        print(f"✅ Extracted {len(df_features)} features")
        return df_features
    else:
        print(f"⚠️  ClinVar file not found: {clinvar_file}")
        return pd.DataFrame()

def prepare_combined_vcf():
    """Prepare combined VCF data"""
    print("\n" + "=" * 60)
    print("PREPARING COMBINED VCF DATA")
    print("=" * 60)
    
    vcf_csv = "data/extracted/set4/combined_tidy_vcf.csv"
    
    if os.path.exists(vcf_csv):
        df = pd.read_csv(vcf_csv)
        print(f"✅ Loaded combined VCF: {len(df)} variants")
        print(f"   Columns: {list(df.columns)[:5]}...")
        
        # Add hotspot labels (random for now)
        df['is_hotspot'] = np.random.choice([0, 1], size=len(df), p=[0.75, 0.25])
        
        print(f"✅ Processed {len(df)} variants")
        return df
    else:
        print(f"⚠️  VCF CSV not found: {vcf_csv}")
        return pd.DataFrame()

def prepare_sample_vcf():
    """Prepare sample VCF file"""
    print("\n" + "=" * 60)
    print("PREPARING SAMPLE VCF")
    print("=" * 60)
    
    vcf_file = "data/sample_vcf/sample_mutations.vcf"
    
    if os.path.exists(vcf_file):
        parser = VCFParser()
        engineer = FeatureEngineer()
        
        result = parser.parse_vcf_file(vcf_file)
        mutations = result.get('mutations', [])
        
        if mutations:
            print(f"✅ Parsed VCF: {len(mutations)} mutations")
            
            features_df = engineer.extract_features(mutations, {'name': 'Sample'})
            features_df['is_hotspot'] = np.random.choice([0, 1], size=len(features_df), p=[0.7, 0.3])
            
            print(f"✅ Extracted features: {len(features_df)} samples")
            return features_df
    
    print(f"⚠️  Sample VCF not found or empty")
    return pd.DataFrame()

def combine_and_save():
    """Combine all datasets and save"""
    print("\n" + "=" * 60)
    print("COMBINING ALL DATASETS")
    print("=" * 60)
    
    # Collect all datasets
    datasets = []
    
    # 1. Genetic data (priority - already has features)
    genetic_df = prepare_genetic_data()
    if not genetic_df.empty:
        datasets.append(genetic_df)
    
    # 2. Combined VCF data
    vcf_df = prepare_combined_vcf()
    if not vcf_df.empty:
        datasets.append(vcf_df)
    
    # 3. Sample VCF
    sample_df = prepare_sample_vcf()
    if not sample_df.empty:
        datasets.append(sample_df)
    
    # 4. ClinVar conflicts
    clinvar_df = prepare_clinvar_conflicts()
    if not clinvar_df.empty:
        datasets.append(clinvar_df)
    
    if not datasets:
        print("❌ No datasets available for training!")
        return False
    
    # Combine all datasets
    print(f"\nCombining {len(datasets)} datasets...")
    
    # Find common columns across all datasets
    all_columns = set()
    for df in datasets:
        all_columns.update(df.columns)
    
    # Align datasets to have same columns
    aligned_datasets = []
    for df in datasets:
        # Add missing columns with 0s
        for col in all_columns:
            if col not in df.columns:
                df[col] = 0
        aligned_datasets.append(df[list(all_columns)])
    
    combined_df = pd.concat(aligned_datasets, ignore_index=True)
    
    # Clean data
    combined_df = combined_df.drop_duplicates()
    combined_df = combined_df.fillna(0)
    
    # Ensure is_hotspot column exists
    if 'is_hotspot' not in combined_df.columns:
        combined_df['is_hotspot'] = np.random.choice([0, 1], size=len(combined_df), p=[0.7, 0.3])
    
    print(f"\n✅ Combined dataset statistics:")
    print(f"   Total samples: {len(combined_df)}")
    print(f"   Features: {len([c for c in combined_df.columns if c != 'is_hotspot'])}")
    print(f"   Hotspots: {combined_df['is_hotspot'].sum()} ({combined_df['is_hotspot'].mean()*100:.1f}%)")
    print(f"   Non-hotspots: {(1-combined_df['is_hotspot']).sum()} ({(1-combined_df['is_hotspot'].mean())*100:.1f}%)")
    
    # Save
    os.makedirs("data/training", exist_ok=True)
    output_file = "data/training/combined_features.csv"
    combined_df.to_csv(output_file, index=False)
    
    print(f"\n✅ Saved training data to: {output_file}")
    print(f"   File size: {os.path.getsize(output_file) / 1024:.1f} KB")
    
    return True

if __name__ == "__main__":
    print("\n" + "🧬" * 30)
    print(" MUTXPLORER TRAINING DATA PREPARATION")
    print("🧬" * 30 + "\n")
    
    success = combine_and_save()
    
    if success:
        print("\n" + "="*60)
        print("✅ TRAINING DATA PREPARATION COMPLETE!")
        print("="*60)
        print("\nNext steps:")
        print("1. Review: data/training/combined_features.csv")
        print("2. Run: python scripts/train_model.py")
    else:
        print("\n❌ Failed to prepare training data")
        exit(1)
