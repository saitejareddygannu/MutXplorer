import React, { useState } from 'react';

const GeneInput = ({ onAnalyze }) => {
  const [inputValue, setInputValue] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (inputValue.trim()) {
      onAnalyze({ query: inputValue.trim() });
    }
  };

  return (
    <div className="upload-section">
      <h2>Gene or Coordinate Analysis</h2>
      <p>Enter a gene symbol (e.g., TP53) or genomic coordinates (e.g., chr17:43044295-43125482) to begin analysis.</p>
      
      <form onSubmit={handleSubmit} className="gene-form">
        <div className="input-group">
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Enter gene or coordinates..."
            className="gene-input"
          />
          <button type="submit" className="analyze-btn">
            Analyze
          </button>
        </div>
      </form>
    </div>
  );
};

export default GeneInput;