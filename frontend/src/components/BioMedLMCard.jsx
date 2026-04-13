import React from 'react';

const BioMedLMCard = ({ summary }) => {
  if (!summary) return null;

  // Parse markdown-like bold (**text**) and bullet points
  const renderFormattedText = (text) => {
    const lines = text.split('\n');

    return lines.map((line, lineIdx) => {
      // Skip empty lines
      if (line.trim() === '') return <br key={lineIdx} />;

      // Bullet points
      if (line.trim().startsWith('•')) {
        const bulletContent = line.trim().substring(1).trim();
        return (
          <div key={lineIdx} className="biomed-bullet">
            <span className="bullet-dot">•</span>
            <span>{renderInlineMarkdown(bulletContent)}</span>
          </div>
        );
      }

      // Regular paragraph
      return <p key={lineIdx} className="biomed-line">{renderInlineMarkdown(line)}</p>;
    });
  };

  // Handle inline **bold** markdown
  const renderInlineMarkdown = (text) => {
    const parts = text.split(/(\*\*.*?\*\*)/g);
    return parts.map((part, idx) => {
      if (part.startsWith('**') && part.endsWith('**')) {
        return <strong key={idx}>{part.slice(2, -2)}</strong>;
      }
      return <span key={idx}>{part}</span>;
    });
  };

  return (
    <div className="biomed-card">
      <div className="biomed-header">
        <span className="biomed-icon">🧠</span>
        <h3>AI Analysis Summary</h3>
      </div>
      <div className="biomed-content">
        {renderFormattedText(summary)}
      </div>
    </div>
  );
};

export default BioMedLMCard;