import React, { useState, useEffect } from 'react';
import FileUpload from './components/FileUpload';
import GeneInput from './components/GeneInput';
import ResultsDisplay from './components/ResultsDisplay';
import Login from './components/Login';
import Register from './components/Register';
import './App.css';

import Toast from './components/Toast';

function App() {
  const [token, setToken] = useState(null);
  const [authMode, setAuthMode] = useState('login'); // 'login' or 'register'
  const [analysisType, setAnalysisType] = useState('gene'); // 'gene' or 'vcf'
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);

  useEffect(() => {
    const storedToken = localStorage.getItem('token');
    if (storedToken) {
      setToken(storedToken);
    }
  }, []);

  const handleAnalysis = async (data) => {
    setLoading(true);
    setError(null);
    setResults(null);

    try {
      let response;
      let headers = { 'Authorization': `Bearer ${token}` };
      let body;

      if (analysisType === 'gene') {
        headers['Content-Type'] = 'application/json';
        body = JSON.stringify(data);
        response = await fetch('/api/analyze/gene', { method: 'POST', headers, body });
      } else if (data.file) {
        const formData = new FormData();
        formData.append('file', data.file);
        body = formData;
        response = await fetch('/api/analyze/vcf', { method: 'POST', headers, body });
      } else {
        throw new Error("No file provided for VCF analysis.");
      }

      if (!response.ok) {
        if (response.status === 401) {
          setToken(null);
          localStorage.removeItem('token');
          throw new Error('Session expired. Please log in again.');
        }
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      setResults(result);
    } catch (err) {
      setError(err.message);
      setToast({ message: err.message, type: 'error' });
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    setToken(null);
    localStorage.removeItem('token');
  };

  if (!token) {
    return (
      <div className="app-container">
        <div className="app-header">
          <h1>🧬 MutXplorer</h1>
          <p>AI-Powered Mutation Hotspot Detection in Coding and Non-Coding Regions</p>
        </div>
        <div className="glass-card">
          <div className="tab-navigation">
            <button onClick={() => setAuthMode('login')} className={`tab-button ${authMode === 'login' ? 'active' : ''}`}>
              Login
            </button>
            <button onClick={() => setAuthMode('register')} className={`tab-button ${authMode === 'register' ? 'active' : ''}`}>
              Register
            </button>
          </div>
          {authMode === 'login' ? <Login setToken={setToken} /> : <Register />}
        </div>
      </div>
    );
  }

  return (
    <div className="app-container">
      <div className="app-header">
        <h1>🧬 MutXplorer</h1>
        <p>AI-Powered Mutation Hotspot Detection with Explainable AI</p>
        <button onClick={handleLogout} className="logout-button">Logout</button>
      </div>

      <div className="glass-card">
        <div className="tab-navigation">
          <button
            className={`tab-button ${analysisType === 'gene' ? 'active' : ''}`}
            onClick={() => setAnalysisType('gene')}
          >
            🧬 Gene Analysis
          </button>
          <button
            className={`tab-button ${analysisType === 'vcf' ? 'active' : ''}`}
            onClick={() => setAnalysisType('vcf')}
          >
            📁 VCF File Analysis
          </button>
        </div>

        {analysisType === 'gene' ? (
          <GeneInput onAnalyze={handleAnalysis} />
        ) : (
          <FileUpload onAnalyze={handleAnalysis} />
        )}
      </div>

      {loading && (
        <div className="glass-card loading-container">
          <div className="loading-spinner"></div>
          <div className="loading-text">
            🔬 Analyzing Genomic Data...
            <br />
            <small>Processing features with Hybrid Ensemble Model</small>
          </div>
        </div>
      )}

      {error && (
        <div className="error-message">
          ⚠️ Error: {error}
        </div>
      )}

      {results && (
        <ResultsDisplay results={results} />
      )}
      {toast && <Toast message={toast.message} type={toast.type} onClose={() => setToast(null)} />}
    </div>
  );
}

export default App;