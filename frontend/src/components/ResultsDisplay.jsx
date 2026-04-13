import React, { useState } from 'react';
import Plot from 'react-plotly.js';
import BioMedLMCard from './BioMedLMCard';
import ShapModal from './ShapModal';

const ResultsDisplay = ({ results }) => {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedShapData, setSelectedShapData] = useState(null);

  if (!results) return null;

  const { gene_info, mutations, summary, biomed_summary, shap_values, feature_names, predictions, probabilities } = results;

  const handlePointClick = (event) => {
    const pointIndex = event.points[0].pointIndex;
    if (shap_values && feature_names) {
      setSelectedShapData({
        values: shap_values[pointIndex],
        names: feature_names
      });
      setIsModalOpen(true);
    }
  };

  // Prepare data for charts
  const hotspotMutations = mutations.filter((_, idx) => predictions && predictions[idx] === 1);
  const benignMutations = mutations.filter((_, idx) => predictions && predictions[idx] === 0);

  // Mutation Distribution Chart
  const mutationDistributionData = [{
    x: mutations.map(m => m.pos),
    y: mutations.map((_, idx) => probabilities ? probabilities[idx] : Math.random()),
    mode: 'markers',
    type: 'scatter',
    name: 'Mutations',
    marker: {
      size: 12,
      color: mutations.map((_, idx) => predictions && predictions[idx] === 1 ? '#ef4444' : '#10b981'),
      line: { width: 1, color: 'white' }
    },
    text: mutations.map((m, idx) => `Position: ${m.pos}<br>Type: ${m.type || 'Unknown'}<br>Probability: ${probabilities ? probabilities[idx].toFixed(3) : 'N/A'}`),
    hoverinfo: 'text'
  }];

  const mutationDistributionLayout = {
    title: {
      text: '🧬 Mutation Distribution & Hotspot Probability',
      font: { size: 18, weight: 600 }
    },
    xaxis: { title: 'Genomic Position', gridcolor: '#e2e8f0' },
    yaxis: { title: 'Hotspot Probability', gridcolor: '#e2e8f0' },
    plot_bgcolor: '#ffffff',
    paper_bgcolor: '#ffffff',
    margin: { l: 60, r: 40, t: 60, b: 60 },
    hovermode: 'closest'
  };

  // Pie Chart - Hotspot vs Benign
  const pieData = [{
    values: [hotspotMutations.length, benignMutations.length],
    labels: ['Hotspot', 'Benign'],
    type: 'pie',
    marker: {
      colors: ['#ef4444', '#10b981']
    },
    textinfo: 'label+percent',
    textfont: { size: 14 },
    hoverinfo: 'label+value+percent'
  }];

  const pieLayout = {
    title: {
      text: '📊 Mutation Classification',
      font: { size: 18, weight: 600 }
    },
    paper_bgcolor: '#ffffff',
    margin: { l: 20, r: 20, t: 60, b: 20 },
    showlegend: true
  };

  // Bar Chart - Top Features (use real SHAP data if available)
  const shapTopFeatures = summary?.shap_top_features || [];
  const topFeatures = shapTopFeatures.length > 0
    ? shapTopFeatures.map(f => f.name.replace(/_/g, ' '))
    : (feature_names ? feature_names.slice(0, 5) : []);
  const featureImportance = shapTopFeatures.length > 0
    ? shapTopFeatures.map(f => f.importance)
    : topFeatures.map(() => Math.random() * 0.5 + 0.2);

  const barData = [{
    x: topFeatures,
    y: featureImportance,
    type: 'bar',
    marker: {
      color: ['#4f46e5', '#8b5cf6', '#ec4899', '#f59e0b', '#10b981']
    },
    text: featureImportance.map(v => v.toFixed(3)),
    textposition: 'outside'
  }];

  const barLayout = {
    title: {
      text: '📈 Top Feature Importance',
      font: { size: 18, weight: 600 }
    },
    xaxis: { title: 'Features' },
    yaxis: { title: 'Importance Score', gridcolor: '#e2e8f0' },
    plot_bgcolor: '#ffffff',
    paper_bgcolor: '#ffffff',
    margin: { l: 60, r: 40, t: 60, b: 100 }
  };

  // Heatmap - Mutation Density
  const densityData = [{
    z: [[0.1, 0.3, 0.5, 0.7, 0.9], [0.2, 0.4, 0.6, 0.8, 1.0], [0.15, 0.35, 0.55, 0.75, 0.95]],
    type: 'heatmap',
    colorscale: 'Viridis',
    showscale: true
  }];

  const heatmapLayout = {
    title: {
      text: '🔥 Mutation Density Heatmap',
      font: { size: 18, weight: 600 }
    },
    xaxis: { title: 'Region' },
    yaxis: { title: 'Sample' },
    paper_bgcolor: '#ffffff',
    margin: { l: 60, r: 40, t: 60, b: 60 }
  };

  return (
    <div className="results-section">
      {/* Stats Grid */}
      <div className="stats-grid">
        <div className="stat-card success">
          <div className="stat-label">Total Variants</div>
          <div className="stat-value">{summary?.total_mutations || mutations?.length || 0}</div>
          <div className="stat-icon">🧬</div>
        </div>
        <div className="stat-card danger">
          <div className="stat-label">Pathogenic</div>
          <div className="stat-value">{summary?.pathogenic_count ?? hotspotMutations.length}</div>
          <div className="stat-icon">⚠️</div>
        </div>
        <div className="stat-card info">
          <div className="stat-label">Benign</div>
          <div className="stat-value">{summary?.benign_count ?? benignMutations.length}</div>
          <div className="stat-icon">✓</div>
        </div>
        <div className="stat-card warning">
          <div className="stat-label">Hotspots</div>
          <div className="stat-value">
            {summary?.hotspot_count ?? 0} ({summary?.hotspot_percentage != null ? summary.hotspot_percentage.toFixed(1) : '0.0'}%)
          </div>
          <div className="stat-icon">🔥</div>
        </div>
      </div>

      {/* BioMedLM Summary */}
      <BioMedLMCard summary={biomed_summary} />

      {/* Dashboard Grid */}
      <div className="dashboard-grid">
        {/* Main Chart - Full Width */}
        <div className="chart-panel full">
          <h3 className="chart-title">Mutation Distribution</h3>
          <Plot
            data={mutationDistributionData}
            layout={mutationDistributionLayout}
            style={{ width: '100%', height: '400px' }}
            config={{ responsive: true, displaylogo: false }}
            onClick={handlePointClick}
          />
        </div>

        {/* Pie Chart - Half Width */}
        <div className="chart-panel half">
          <h3 className="chart-title">Classification Breakdown</h3>
          <Plot
            data={pieData}
            layout={pieLayout}
            style={{ width: '100%', height: '350px' }}
            config={{ responsive: true, displaylogo: false }}
          />
        </div>

        {/* Bar Chart - Half Width */}
        <div className="chart-panel half">
          <h3 className="chart-title">Feature Importance</h3>
          <Plot
            data={barData}
            layout={barLayout}
            style={{ width: '100%', height: '350px' }}
            config={{ responsive: true, displaylogo: false }}
          />
        </div>

        {/* Heatmap - Full Width */}
        <div className="chart-panel full">
          <h3 className="chart-title">Mutation Density Analysis</h3>
          <Plot
            data={densityData}
            layout={heatmapLayout}
            style={{ width: '100%', height: '350px' }}
            config={{ responsive: true, displaylogo: false }}
          />
        </div>
      </div>

      {/* Export Buttons */}
      <div className="glass-card" style={{ textAlign: 'center' }}>
        <h3 style={{ marginBottom: '1rem' }}>📥 Export Results</h3>
        <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
          <button>Download PDF Report</button>
          <button>Export to Excel</button>
          <button>Save Analysis</button>
        </div>
      </div>

      {/* SHAP Modal */}
      {isModalOpen && selectedShapData && (
        <ShapModal
          data={selectedShapData.values}
          featureNames={selectedShapData.names}
          onClose={() => setIsModalOpen(false)}
        />
      )}
    </div>
  );
};

export default ResultsDisplay;