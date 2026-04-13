"""
SHAP Visualization Module
Generates SHAP explanation plots for model interpretability
"""

import logging
import os
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import shap
import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
from io import BytesIO
import base64

logger = logging.getLogger(__name__)

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.dpi'] = 100
plt.rcParams['savefig.dpi'] = 150


class SHAPVisualizer:
    """
    Creates SHAP visualization plots for model explanations
    """
    
    def __init__(self, output_dir: str = "static/shap_plots"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        logger.info(f"SHAP Visualizer initialized with output directory: {output_dir}")
    
    def generate_summary_plot(self, shap_values: np.ndarray, features: pd.DataFrame, 
                             feature_names: List[str], plot_type: str = "dot") -> str:
        """
        Generate SHAP summary plot showing feature importance
        
        Args:
            shap_values: SHAP values array
            features: Feature dataframe
            feature_names: List of feature names
            plot_type: 'dot' or 'bar'
        
        Returns:
            Path to saved plot
        """
        try:
            plt.figure(figsize=(10, 8))
            shap.summary_plot(shap_values, features, feature_names=feature_names, 
                            plot_type=plot_type, show=False)
            
            filename = f"shap_summary_{plot_type}.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.tight_layout()
            plt.savefig(filepath, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Generated SHAP summary plot: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error generating SHAP summary plot: {str(e)}")
            raise
    
    def generate_bar_plot(self, shap_values: np.ndarray, feature_names: List[str], 
                         max_display: int = 10) -> str:
        """
        Generate SHAP bar plot showing mean absolute SHAP values
        
        Args:
            shap_values: SHAP values array
            feature_names: List of feature names
            max_display: Maximum number of features to display
        
        Returns:
            Path to saved plot
        """
        try:
            # Calculate mean absolute SHAP values
            mean_abs_shap = np.abs(shap_values).mean(axis=0)
            
            # Create dataframe and sort
            importance_df = pd.DataFrame({
                'feature': feature_names,
                'importance': mean_abs_shap
            }).sort_values('importance', ascending=False).head(max_display)
            
            # Create plot
            plt.figure(figsize=(10, 6))
            plt.barh(range(len(importance_df)), importance_df['importance'], 
                    color='steelblue', alpha=0.8)
            plt.yticks(range(len(importance_df)), importance_df['feature'])
            plt.xlabel('Mean |SHAP value|', fontsize=12)
            plt.ylabel('Feature', fontsize=12)
            plt.title('Feature Importance (SHAP)', fontsize=14, fontweight='bold')
            plt.gca().invert_yaxis()
            
            filename = "shap_bar_plot.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.tight_layout()
            plt.savefig(filepath, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Generated SHAP bar plot: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error generating SHAP bar plot: {str(e)}")
            raise
    
    def generate_dependence_plot(self, shap_values: np.ndarray, features: pd.DataFrame,
                                feature_names: List[str], feature_index: int = 0,
                                interaction_index: str = "auto") -> str:
        """
        Generate SHAP dependence plot for a specific feature
        
        Args:
            shap_values: SHAP values array
            features: Feature dataframe
            feature_names: List of feature names
            feature_index: Index of feature to plot
            interaction_index: Feature to use for coloring ('auto' for automatic selection)
        
        Returns:
            Path to saved plot
        """
        try:
            plt.figure(figsize=(10, 6))
            shap.dependence_plot(feature_index, shap_values, features, 
                               feature_names=feature_names,
                               interaction_index=interaction_index,
                               show=False)
            
            feature_name = feature_names[feature_index] if feature_index < len(feature_names) else str(feature_index)
            filename = f"shap_dependence_{feature_name}.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.tight_layout()
            plt.savefig(filepath, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Generated SHAP dependence plot: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error generating SHAP dependence plot: {str(e)}")
            raise
    
    def generate_waterfall_plot(self, shap_values: np.ndarray, features: pd.DataFrame,
                               feature_names: List[str], sample_index: int = 0,
                               base_value: float = 0.0) -> str:
        """
        Generate SHAP waterfall plot for a single prediction
        
        Args:
            shap_values: SHAP values array
            features: Feature dataframe
            feature_names: List of feature names
            sample_index: Index of sample to explain
            base_value: Base value (expected value)
        
        Returns:
            Path to saved plot
        """
        try:
            plt.figure(figsize=(10, 8))
            
            # Get SHAP values for specific sample
            sample_shap = shap_values[sample_index]
            sample_features = features.iloc[sample_index]
            
            # Create explanation object
            explanation = shap.Explanation(
                values=sample_shap,
                base_values=base_value,
                data=sample_features.values,
                feature_names=feature_names
            )
            
            shap.waterfall_plot(explanation, show=False)
            
            filename = f"shap_waterfall_sample_{sample_index}.png"
            filepath = os.path.join(self.output_dir, filename)
            plt.tight_layout()
            plt.savefig(filepath, bbox_inches='tight')
            plt.close()
            
            logger.info(f"Generated SHAP waterfall plot: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error generating SHAP waterfall plot: {str(e)}")
            raise
    
    def generate_force_plot_html(self, shap_values: np.ndarray, features: pd.DataFrame,
                                feature_names: List[str], base_value: float = 0.0,
                                sample_index: Optional[int] = None) -> str:
        """
        Generate interactive SHAP force plot as HTML
        
        Args:
            shap_values: SHAP values array
            features: Feature dataframe
            feature_names: List of feature names
            base_value: Base value (expected value)
            sample_index: If provided, plot single sample; otherwise plot all
        
        Returns:
            Path to saved HTML file
        """
        try:
            if sample_index is not None:
                # Single sample
                force_plot = shap.force_plot(
                    base_value,
                    shap_values[sample_index],
                    features.iloc[sample_index],
                    feature_names=feature_names
                )
                filename = f"shap_force_sample_{sample_index}.html"
            else:
                # All samples
                force_plot = shap.force_plot(
                    base_value,
                    shap_values,
                    features,
                    feature_names=feature_names
                )
                filename = "shap_force_all.html"
            
            filepath = os.path.join(self.output_dir, filename)
            shap.save_html(filepath, force_plot)
            
            logger.info(f"Generated SHAP force plot: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error generating SHAP force plot: {str(e)}")
            raise
    
    def generate_all_plots(self, shap_values: np.ndarray, features: pd.DataFrame,
                          feature_names: List[str], base_value: float = 0.0) -> Dict[str, str]:
        """
        Generate all SHAP visualization plots
        
        Args:
            shap_values: SHAP values array
            features: Feature dataframe
            feature_names: List of feature names
            base_value: Base value for waterfall/force plots
        
        Returns:
            Dictionary mapping plot type to file path
        """
        plots = {}
        
        try:
            # Summary plots
            plots['summary_dot'] = self.generate_summary_plot(shap_values, features, feature_names, "dot")
            plots['summary_bar'] = self.generate_summary_plot(shap_values, features, feature_names, "bar")
            
            # Bar plot
            plots['bar'] = self.generate_bar_plot(shap_values, feature_names)
            
            # Dependence plot for top feature
            if len(feature_names) > 0:
                mean_abs_shap = np.abs(shap_values).mean(axis=0)
                top_feature_idx = np.argmax(mean_abs_shap)
                plots['dependence'] = self.generate_dependence_plot(
                    shap_values, features, feature_names, top_feature_idx
                )
            
            # Waterfall for first sample
            if len(shap_values) > 0:
                plots['waterfall'] = self.generate_waterfall_plot(
                    shap_values, features, feature_names, 0, base_value
                )
            
            # Force plot HTML
            plots['force_html'] = self.generate_force_plot_html(
                shap_values, features, feature_names, base_value, 0
            )
            
            logger.info(f"Generated {len(plots)} SHAP plots")
            return plots
            
        except Exception as e:
            logger.error(f"Error generating all SHAP plots: {str(e)}")
            raise
    
    def plot_to_base64(self, filepath: str) -> str:
        """
        Convert plot image to base64 string for embedding in HTML/JSON
        
        Args:
            filepath: Path to image file
        
        Returns:
            Base64 encoded string
        """
        try:
            with open(filepath, 'rb') as f:
                img_data = f.read()
            return base64.b64encode(img_data).decode('utf-8')
        except Exception as e:
            logger.error(f"Error converting plot to base64: {str(e)}")
            raise
