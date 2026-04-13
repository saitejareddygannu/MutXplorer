import React from 'react';

const ShapModal = ({ data, featureNames, onClose }) => {
  if (!data || !featureNames) return null;

  // Combine feature names with their SHAP values and sort by impact
  const shapData = data
    .map((value, index) => ({ name: featureNames[index], value }))
    .sort((a, b) => Math.abs(b.value) - Math.abs(a.value))
    .slice(0, 10); // Show top 10 features

  const maxAbsValue = Math.max(...shapData.map(d => Math.abs(d.value)));

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={e => e.stopPropagation()}>
        <button className="modal-close" onClick={onClose}>&times;</button>
        <h3>SHAP Explanation</h3>
        <p>Feature contribution to hotspot prediction</p>
        <div className="shap-chart">
          {shapData.map((item, index) => (
            <div key={index} className="shap-bar-container">
              <span className="shap-label">{item.name}</span>
              <div className="shap-bar-wrapper">
                <div
                  className={`shap-bar ${item.value > 0 ? 'positive' : 'negative'}`}
                  style={{ width: `${(Math.abs(item.value) / maxAbsValue) * 100}%` }}
                ></div>
                <span className="shap-value">{item.value.toFixed(4)}</span>
              </div>
            </div>
          ))}
        </div>
        <div className="shap-legend">
          <div className="legend-item"><span className="color-box positive"></span> Increases likelihood</div>
          <div className="legend-item"><span className="color-box negative"></span> Decreases likelihood</div>
        </div>
      </div>
    </div>
  );
};

export default ShapModal;
