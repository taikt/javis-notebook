import { useState, useEffect } from 'react';
import type { MessageResponse } from '../api/chat';
import '../styles/ChatMessage.css';

interface ChatMessageProps {
  message: MessageResponse;
}

interface Citation {
  source_id: string;
  source_name: string;
  file_type?: string;
  page_number?: number;
  slide_number?: number;
  section_title?: string;
  preview: string;
}

export const ChatMessage = ({ message }: ChatMessageProps) => {
  const [selectedCitation, setSelectedCitation] = useState<Citation | null>(null);

  useEffect(() => {
    console.log('[ChatMessage] Rendering message:', {
      id: message.id,
      role: message.role,
      status: message.status,
      contentLength: message.content?.length || 0,
      hasMetadata: !!message.metadata,
      hasSources: !!message.metadata?.sources,
      sourcesCount: message.metadata?.sources?.length || 0,
      hasCitations: !!message.metadata?.citations,
      citationsCount: message.metadata?.citations?.length || 0,
      metadata: message.metadata
    });
  }, [message]);
  
  const isUser = message.role === 'user';
  const isProcessing = message.status === 'processing';
  const isError = message.status === 'error';

  // Parse and render content with clickable citations
  const renderContentWithCitations = (content: string, citations?: Citation[]) => {
    console.log('[renderContentWithCitations] Called with:', {
      contentLength: content.length,
      hasCitations: !!citations,
      citationsCount: citations?.length || 0,
      citations,
      firstCitationType: citations?.[0] ? typeof citations[0] : 'none',
      firstCitationKeys: citations?.[0] ? Object.keys(citations[0]) : []
    });
  
    if (!citations || citations.length === 0) {
      console.warn('[renderContentWithCitations] No citations available');
      return <span>{content}</span>;
    }
  
    // Validate citations are objects, not strings
    if (typeof citations[0] === 'string') {
      console.error('[renderContentWithCitations] ❌ Citations are strings, expected objects!', citations);
      return <span>{content}</span>;
    }
  
    // Extract all citation numbers from content
    const citationNumbers = new Set<number>();
    const citationRegex = /\[(\d+)\]/g;
    let match;
    while ((match = citationRegex.exec(content)) !== null) {
      citationNumbers.add(parseInt(match[1]));
    }
    
    // Build map: citation number → citation object
    const citationMap = new Map<number, Citation>();
    const sortedNumbers = Array.from(citationNumbers).sort((a, b) => a - b);
    
    sortedNumbers.forEach((num, index) => {
      if (index < citations.length) {
        citationMap.set(num, citations[index]);
        console.log(`[Citation Map] [${num}] →`, {
          source: citations[index].source_name,
          hasPreview: !!citations[index].preview,
          previewLength: citations[index].preview?.length || 0
        });
      }
    });

    // Split by citation pattern [number]
    const parts = content.split(/(\[\d+\])/g);
    console.log('[renderContentWithCitations] Split into parts:', parts.length, 'Citation map size:', citationMap.size);
    
    return (
      <>
        {parts.map((part, index) => {
          // Check if part is a citation [number]
          const match = part.match(/^\[(\d+)\]$/);
          
          if (match) {
            const citationNumber = parseInt(match[1]);
            const citation = citationMap.get(citationNumber);
            
            console.log('[Citation Match]', {
              part,
              citationNumber,
              hasCitation: !!citation,
              totalCitations: citations.length,
              mapSize: citationMap.size,
              citation: citation ? citation.source_name : 'NOT FOUND IN MAP'
            });
            
            if (citation) {
              return (
                <span
                  key={index}
                  className="citation-link"
                  onClick={(e) => {
                    e.stopPropagation();
                    console.log('[Citation Clicked]', {
                      citationNumber,
                      citation,
                      preview: citation.preview
                    });
                    setSelectedCitation(citation);
                  }}
                  title={`Click to preview: ${citation.source_name}`}
                >
                  {part}
                </span>
              );
            }
          }
          
          return <span key={index}>{part}</span>;
        })}
      </>
    );
  };

  return (
    <>
      <div className={`chat-message ${isUser ? 'chat-message-user' : 'chat-message-assistant'}`}>
        {/* Message Bubble */}
        <div className="chat-message-bubble">
          {/* Header - Only timestamp */}
          <div className="chat-message-header">
            <span className="chat-message-timestamp">
              {new Date(message.created_at).toLocaleTimeString('en-US', { 
                hour: '2-digit', 
                minute: '2-digit',
                hour12: true 
              })}
            </span>
          </div>

          {/* Body */}
          <div className="chat-message-body">
            {/* Processing State */}
            {isProcessing && (
              <div className="chat-message-processing">
                <div className="processing-spinner"></div>
                <span className="processing-text">Thinking...</span>
              </div>
            )}

            {/* Error State */}
            {isError && (
              <div className="chat-message-error">
                <span className="error-icon">⚠️</span>
                <div className="error-content">
                  <p className="error-title">Error</p>
                  <p className="error-detail">{message.error || 'Unknown error occurred'}</p>
                </div>
              </div>
            )}

            {/* Completed State */}
            {!isProcessing && !isError && (
              <div className="chat-message-content">
                {renderContentWithCitations(
                  message.content,
                  message.metadata?.citations as Citation[] | undefined
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Citation Preview Modal */}
      {selectedCitation && (
        <div 
          className="citation-modal-overlay" 
          onClick={() => {
            console.log('[Modal] Closing citation modal');
            setSelectedCitation(null);
          }}
        >
          <div 
            className="citation-modal" 
            onClick={(e) => e.stopPropagation()}
          >
            <div className="citation-header">
              <h3>📄 {selectedCitation.source_name}</h3>
              <button 
                className="citation-close-btn" 
                onClick={() => setSelectedCitation(null)}
                aria-label="Close"
              >
                ✕
              </button>
            </div>
            
            <div className="citation-body">
              {/* Citation metadata */}
              <div className="citation-meta-section">
                {selectedCitation.page_number && (
                  <div className="citation-meta-item">
                    <span className="meta-icon">📖</span>
                    <span className="meta-label">Page:</span>
                    <span className="meta-value">{selectedCitation.page_number}</span>
                  </div>
                )}
                {selectedCitation.slide_number && (
                  <div className="citation-meta-item">
                    <span className="meta-icon">🎞️</span>
                    <span className="meta-label">Slide:</span>
                    <span className="meta-value">{selectedCitation.slide_number}</span>
                  </div>
                )}
                {selectedCitation.section_title && (
                  <div className="citation-meta-item">
                    <span className="meta-icon">📑</span>
                    <span className="meta-label">Section:</span>
                    <span className="meta-value">{selectedCitation.section_title}</span>
                  </div>
                )}
                {selectedCitation.file_type && (
                  <div className="citation-meta-item">
                    <span className="meta-icon">📋</span>
                    <span className="meta-label">Type:</span>
                    <span className="meta-value">{selectedCitation.file_type.toUpperCase()}</span>
                  </div>
                )}
              </div>
              
              {/* Text preview */}
              <div className="citation-preview-section">
                <h4 className="preview-title">Text Preview</h4>
                <p className="preview-text">{selectedCitation.preview}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
};