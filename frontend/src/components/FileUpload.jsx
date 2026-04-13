import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';

const FileUpload = ({ onAnalyze }) => {
  const [uploadedFile, setUploadedFile] = useState(null);
  const [validationError, setValidationError] = useState(null);

  const onDrop = useCallback((acceptedFiles) => {
    const file = acceptedFiles[0];
    if (file) {
      // Basic validation: size limit 50MB
      if (file.size > 50 * 1024 * 1024) {
        setValidationError('File is too large (max 50 MB).');
        setUploadedFile(null);
        return;
      }
      setValidationError(null);
      setUploadedFile(file);
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/vcf': ['.vcf'],
      'application/gzip': ['.vcf.gz'],
    },
    multiple: false,
  });

  const handleAnalyzeClick = () => {
    if (uploadedFile) {
      onAnalyze({ file: uploadedFile });
    }
  };

  return (
    <div className="upload-section">
      <h2>Upload VCF File</h2>
      <p>Upload a VCF file to analyze mutation hotspots.</p>
      
      <div {...getRootProps()} className={`dropzone ${isDragActive ? 'active' : ''}`}>
        <input {...getInputProps()} />
        {isDragActive ? (
          <p>Drop the VCF file here...</p>
        ) : (
          <p>Drag & drop a VCF file here, or click to select</p>
        )}
      </div>

      {uploadedFile && (
        <div className="file-info">
          <p>Selected file: {uploadedFile.name}</p>
          <p>Size: {(uploadedFile.size / 1024 / 1024).toFixed(2)} MB</p>
          <button onClick={handleAnalyzeClick} className="analyze-btn">
            Analyze Mutations
          </button>
        </div>
      )}
      {validationError && <div className="error">{validationError}</div>}
    </div>
  );
};

export default FileUpload;