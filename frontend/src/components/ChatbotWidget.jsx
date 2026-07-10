import React, { useState, useRef, useEffect } from 'react';
import './ChatbotWidget.css';

const ChatbotWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState([
    {
      id: 1,
      role: 'assistant',
      content: '👋 Welcome to YakshaAI! I\'m your Yakshagana expert. Ask me anything about this classical art form or how to use our platform! You can also share an image or document with me.',
      timestamp: new Date(),
    },
  ]);
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [aiAvailable, setAiAvailable] = useState(true);
  
  // Media states
  const [selectedFile, setSelectedFile] = useState(null);
  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const [cameraError, setCameraError] = useState('');
  
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);
  const videoRef = useRef(null);
  const streamRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    checkAIHealth();
  }, []);

  // Cleanup camera stream on unmount
  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, []);

  const checkAIHealth = async () => {
    try {
      const response = await fetch('http://127.0.0.1:8000/ai/health');
      const data = await response.json();
      setAiAvailable(data.status === 'healthy');
    } catch (error) {
      setAiAvailable(false);
    }
  };

  const handleFileSelect = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (file.size > 10 * 1024 * 1024) {
        alert("File is too large. Maximum size is 10MB.");
        return;
      }
      setSelectedFile({
        file,
        previewUrl: file.type.startsWith('image/') ? URL.createObjectURL(file) : null,
        name: file.name,
        type: file.type
      });
    }
    // Reset input
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const clearSelectedFile = () => {
    if (selectedFile?.previewUrl) {
      URL.revokeObjectURL(selectedFile.previewUrl);
    }
    setSelectedFile(null);
  };

  const openCamera = async () => {
    setIsCameraOpen(true);
    setCameraError('');
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { facingMode: 'environment' } 
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch (err) {
      setCameraError('Could not access camera. Please check permissions.');
      console.error('Camera error:', err);
    }
  };

  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    setIsCameraOpen(false);
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth;
    canvas.height = videoRef.current.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
    
    canvas.toBlob((blob) => {
      if (blob) {
        const file = new File([blob], "camera_capture.jpg", { type: "image/jpeg" });
        setSelectedFile({
          file,
          previewUrl: URL.createObjectURL(blob),
          name: "camera_capture.jpg",
          type: "image/jpeg"
        });
        stopCamera();
      }
    }, 'image/jpeg', 0.8);
  };

  const sendMessage = async () => {
    if (!inputValue.trim() && !selectedFile) return;

    const newMessage = {
      id: messages.length + 1,
      role: 'user',
      content: inputValue,
      timestamp: new Date(),
      media: selectedFile ? {
        url: selectedFile.previewUrl,
        name: selectedFile.name,
        type: selectedFile.type
      } : null
    };

    setMessages((prev) => [...prev, newMessage]);
    const currentInput = inputValue;
    const currentFile = selectedFile?.file;
    
    setInputValue('');
    clearSelectedFile();
    setIsLoading(true);

    try {
      const conversationHistory = messages
        .filter((msg) => msg.role !== 'assistant' || msg.id !== 1)
        .map((msg) => ({
          role: msg.role,
          content: msg.content || (msg.media ? `[Attached File: ${msg.media.name}]` : ""),
        }));

      let response;
      
      // If there's a file, we must use multipart/form-data endpoint
      if (currentFile) {
        const formData = new FormData();
        formData.append('message', currentInput);
        formData.append('conversation_history', JSON.stringify(conversationHistory));
        formData.append('file', currentFile);
        
        response = await fetch('http://127.0.0.1:8000/ai/chat-with-media', {
          method: 'POST',
          body: formData,
        });
      } else {
        // Standard text chat
        response = await fetch('http://127.0.0.1:8000/ai/chat', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            message: currentInput,
            conversation_history: conversationHistory,
          }),
        });
      }

      if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
      }

      const data = await response.json();

      const aiMessage = {
        id: messages.length + 2,
        role: 'assistant',
        content: data.message,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, aiMessage]);
    } catch (error) {
      console.error('Chat error:', error);
      
      let errorContent = '❌ ';
      if (error.message.includes('API error')) {
        if (!aiAvailable) {
          errorContent += 'AI service unavailable. Make sure backend is running.';
        } else {
          errorContent += 'Server error or quota exceeded. If using Gemini, please check your API limits.';
        }
      } else if (error.message.includes('Failed to fetch')) {
        errorContent += 'Cannot connect to server. Make sure backend is running on port 8000.';
      } else {
        errorContent += 'An error occurred. Please try again.';
      }
      
      const errorMessage = {
        id: messages.length + 2,
        role: 'assistant',
        content: errorContent,
        timestamp: new Date(),
        isError: true,
      };
      setMessages((prev) => [...prev, errorMessage]);
      if (!error.message.includes('API error')) setAiAvailable(false);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div className="chatbot-widget">
      {/* Camera Modal */}
      {isCameraOpen && (
        <div className="camera-modal">
          <div className="camera-header">
            <h4>Take a Photo</h4>
            <button onClick={stopCamera}>✕</button>
          </div>
          {cameraError ? (
            <div className="camera-error">{cameraError}</div>
          ) : (
            <video ref={videoRef} autoPlay playsInline className="camera-video" />
          )}
          <div className="camera-controls">
            {!cameraError && (
              <button className="capture-btn" onClick={capturePhoto}>📸 Capture</button>
            )}
          </div>
        </div>
      )}

      {/* Chat Window */}
      {isOpen && !isCameraOpen && (
        <div className="chat-window">
          <div className="chat-header">
            <div className="header-content">
              <h3>🎭 Yakshagana AI Assistant</h3>
              <p className={`status ${aiAvailable ? 'online' : 'offline'}`}>
                {aiAvailable ? '● Online' : '● Offline'}
              </p>
            </div>
            <button className="close-btn" onClick={() => setIsOpen(false)}>
              ✕
            </button>
          </div>

          <div className="chat-messages">
            {messages.map((message) => (
              <div key={message.id} className={`message ${message.role}`}>
                <div className={`message-content ${message.isError ? 'error' : ''}`}>
                  {message.media && (
                    <div className="message-media">
                      {message.media.url ? (
                        <img src={message.media.url} alt="attached" className="chat-img" />
                      ) : (
                        <div className="chat-doc">📄 {message.media.name}</div>
                      )}
                    </div>
                  )}
                  {message.content && <div>{message.content}</div>}
                </div>
                <span className="message-time">
                  {message.timestamp.toLocaleTimeString([], {
                    hour: '2-digit',
                    minute: '2-digit',
                  })}
                </span>
              </div>
            ))}
            {isLoading && (
              <div className="message assistant">
                <div className="message-content typing">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
          
          {/* File Preview Area */}
          {selectedFile && (
            <div className="file-preview-area">
              <div className="file-preview">
                {selectedFile.previewUrl ? (
                  <img src={selectedFile.previewUrl} alt="preview" />
                ) : (
                  <div className="doc-preview">📄</div>
                )}
                <span className="file-name">{selectedFile.name}</span>
                <button className="remove-file-btn" onClick={clearSelectedFile}>✕</button>
              </div>
            </div>
          )}

          <div className="chat-input-area">
            <div className="input-actions">
              <input 
                type="file" 
                ref={fileInputRef} 
                onChange={handleFileSelect} 
                style={{display: 'none'}} 
                accept="image/jpeg,image/png,image/gif,image/webp,application/pdf,text/plain,text/csv"
              />
              <button 
                className="action-btn" 
                title="Attach file" 
                onClick={() => fileInputRef.current?.click()}
                disabled={!aiAvailable || isLoading}
              >
                📎
              </button>
              <button 
                className="action-btn" 
                title="Use camera" 
                onClick={openCamera}
                disabled={!aiAvailable || isLoading}
              >
                📷
              </button>
            </div>
            
            <textarea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Ask me anything..."
              disabled={!aiAvailable || isLoading}
              rows="1"
            />
            
            <button 
              className="send-btn" 
              onClick={sendMessage} 
              disabled={isLoading || (!inputValue.trim() && !selectedFile) || !aiAvailable}
            >
              {isLoading ? '⏳' : '📤'}
            </button>
          </div>
        </div>
      )}

      {/* Toggle Button */}
      <button
        className="chat-toggle-btn"
        onClick={() => setIsOpen(!isOpen)}
        title={isOpen ? 'Close chat' : 'Open chat'}
      >
        {isOpen ? '✕' : '💬'}
      </button>
    </div>
  );
};

export default ChatbotWidget;
