import React from 'react';

/**
 * Component for beautifully formatted news content
 * - Auto-splits into paragraphs
 * - Highlights quotes
 * - Better typography
 */
const FormattedNewsContent = ({ content }) => {
  if (!content) return null;

  // Split content into paragraphs
  const paragraphs = content
    .split('\n')
    .filter(p => p.trim().length > 0)
    .map(p => p.trim());

  // If no line breaks, try to split by sentences for better readability
  if (paragraphs.length === 1 && content.length > 500) {
    const sentences = content.match(/[^.!?]+[.!?]+/g) || [content];
    const groupedParagraphs = [];
    let currentGroup = [];
    let currentLength = 0;

    sentences.forEach((sentence) => {
      currentGroup.push(sentence.trim());
      currentLength += sentence.length;

      // Group ~3-4 sentences per paragraph
      if (currentLength > 300) {
        groupedParagraphs.push(currentGroup.join(' '));
        currentGroup = [];
        currentLength = 0;
      }
    });

    if (currentGroup.length > 0) {
      groupedParagraphs.push(currentGroup.join(' '));
    }

    return (
      <div className="space-y-6">
        {groupedParagraphs.map((para, idx) => (
          <Paragraph key={idx} text={para} />
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {paragraphs.map((para, idx) => (
        <Paragraph key={idx} text={para} />
      ))}
    </div>
  );
};

const Paragraph = ({ text }) => {
  // Check if it's a quote (starts with ", ', or «)
  const isQuote = /^["'«]/.test(text.trim());
  
  // Check if it contains numbers/stats
  const hasStats = /\d+%|\$\d+|€\d+|₴\d+|\d+\s?(млн|млрд|тыс|million|billion|thousand)/i.test(text);

  if (isQuote) {
    return (
      <blockquote className="border-l-4 border-cyan-500 pl-6 py-2 my-4 bg-cyan-500/5 rounded-r">
        <p className="text-gray-300 text-lg leading-relaxed italic">
          {text}
        </p>
      </blockquote>
    );
  }

  if (hasStats) {
    // Highlight numbers in text
    const parts = text.split(/(\d+[%€$₴]?|\d+\s?(?:млн|млрд|тыс|million|billion|thousand))/gi);
    
    return (
      <p className="text-gray-300 text-lg leading-relaxed">
        {parts.map((part, idx) => {
          if (/\d/.test(part)) {
            return (
              <span key={idx} className="text-cyan-400 font-semibold">
                {part}
              </span>
            );
          }
          return <span key={idx}>{part}</span>;
        })}
      </p>
    );
  }

  return (
    <p className="text-gray-300 text-lg leading-relaxed">
      {text}
    </p>
  );
};

export default FormattedNewsContent;
