import React, { useState, useEffect, useRef } from 'react';
import './App.css';
import { Button } from './components/ui/button';
import { Input } from './components/ui/input';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Mic, MicOff, Send, Power, Volume2, VolumeX } from 'lucide-react';
import axios from 'axios';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

function App() {
  const [currentView, setCurrentView] = useState('splash'); // splash, login, jarvis
  const [loginMode, setLoginMode] = useState('email'); // email or phone
  const [user, setUser] = useState(null);
  const [isListening, setIsListening] = useState(false);
  const [message, setMessage] = useState('');
  const [chatHistory, setChatHistory] = useState([]);
  const [isJarvisActive, setIsJarvisActive] = useState(false);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [loginData, setLoginData] = useState({ email: '', password: '', phone: '' });
  const [isHologramVisible, setIsHologramVisible] = useState(false);
  
  const recognitionRef = useRef(null);
  const synthRef = useRef(null);
  const chatContainerRef = useRef(null);

  // Initialize speech synthesis
  useEffect(() => {
    if ('speechSynthesis' in window) {
      synthRef.current = window.speechSynthesis;
    }
  }, []);

  // Splash screen animation
  useEffect(() => {
    if (currentView === 'splash') {
      const timer = setTimeout(() => {
        setIsHologramVisible(true);
        setTimeout(() => {
          setIsHologramVisible(false);
          setTimeout(() => {
            setCurrentView('login');
          }, 1000);
        }, 2000);
      }, 3000);
      return () => clearTimeout(timer);
    }
  }, [currentView]);

  // Initialize speech recognition
  useEffect(() => {
    if ('webkitSpeechRecognition' in window) {
      recognitionRef.current = new window.webkitSpeechRecognition();
      recognitionRef.current.continuous = true;
      recognitionRef.current.interimResults = true;
      recognitionRef.current.lang = 'en-US';

      recognitionRef.current.onresult = (event) => {
        const transcript = Array.from(event.results)
          .map(result => result[0].transcript)
          .join('');
        
        if (event.results[event.results.length - 1].isFinal) {
          setMessage(transcript);
          handleSendMessage(transcript);
        }
      };

      recognitionRef.current.onerror = (event) => {
        console.error('Speech recognition error:', event.error);
        setIsListening(false);
      };

      recognitionRef.current.onend = () => {
        setIsListening(false);
      };
    }
  }, []);

  // Auto-scroll chat
  useEffect(() => {
    if (chatContainerRef.current) {
      chatContainerRef.current.scrollTop = chatContainerRef.current.scrollHeight;
    }
  }, [chatHistory]);

  const handleLogin = async (e) => {
    e.preventDefault();
    try {
      const response = await axios.post(`${API}/login`, {
        email: loginData.email,
        password: loginData.password
      });
      
      localStorage.setItem('jarvis_token', response.data.token);
      setUser({ id: response.data.user_id, email: loginData.email });
      
      // Show JARVIS activation animation
      setCurrentView('jarvis');
      setTimeout(() => {
        setIsJarvisActive(true);
        speakText("Good day, sir. JARVIS is now online and at your service.");
      }, 2000);
      
    } catch (error) {
      console.error('Login failed:', error);
      alert('Login failed. Please check your credentials.');
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    try {
      const response = await axios.post(`${API}/register`, {
        email: loginData.email,
        password: loginData.password,
        phone: loginData.phone || null
      });
      
      localStorage.setItem('jarvis_token', response.data.token);
      setUser({ id: response.data.user_id, email: loginData.email });
      
      setCurrentView('jarvis');
      setTimeout(() => {
        setIsJarvisActive(true);
        speakText("Welcome to the JARVIS system. Registration successful. How may I assist you today?");
      }, 2000);
      
    } catch (error) {
      console.error('Registration failed:', error);
      alert('Registration failed. User may already exist.');
    }
  };

  const toggleListening = () => {
    if (!recognitionRef.current) {
      alert('Speech recognition not supported in this browser');
      return;
    }

    if (isListening) {
      recognitionRef.current.stop();
      setIsListening(false);
    } else {
      recognitionRef.current.start();
      setIsListening(true);
    }
  };

  const speakText = (text) => {
    if (synthRef.current && 'speechSynthesis' in window) {
      synthRef.current.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 0.9;
      utterance.pitch = 1;
      utterance.volume = 0.8;
      
      // Try to find a British English voice
      const voices = synthRef.current.getVoices();
      const britishVoice = voices.find(voice => 
        voice.lang.includes('en-GB') || voice.name.includes('UK') || voice.name.includes('British')
      );
      if (britishVoice) {
        utterance.voice = britishVoice;
      }

      utterance.onstart = () => setIsSpeaking(true);
      utterance.onend = () => setIsSpeaking(false);
      
      synthRef.current.speak(utterance);
    }
  };

  const handleSendMessage = async (messageText = message) => {
    if (!messageText.trim() || !user) return;

    const userMessage = { type: 'user', content: messageText, timestamp: new Date() };
    setChatHistory(prev => [...prev, userMessage]);
    setMessage('');

    try {
      const response = await axios.post(`${API}/chat`, {
        message: messageText,
        user_id: user.id
      });

      const jarvisMessage = { 
        type: 'jarvis', 
        content: response.data.response, 
        timestamp: new Date() 
      };
      setChatHistory(prev => [...prev, jarvisMessage]);
      
      // Speak the response
      speakText(response.data.response);
      
    } catch (error) {
      console.error('Chat error:', error);
      const errorMessage = { 
        type: 'jarvis', 
        content: 'I apologize, but I\'m experiencing technical difficulties. Please try again.', 
        timestamp: new Date() 
      };
      setChatHistory(prev => [...prev, errorMessage]);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  if (currentView === 'splash') {
    return (
      <div className="jarvis-splash">
        <div className="hologram-container">
          <div className="jarvis-logo">
            <div className="arc-reactor"></div>
            <div className="jarvis-text">JARVIS</div>
            <div className="initializing-text">Initializing...</div>
          </div>
          
          {isHologramVisible && (
            <div className="iron-man-hologram">
              <div className="hologram-figure"></div>
              <div className="hologram-glow"></div>
            </div>
          )}
        </div>
        
        <div className="tech-grid"></div>
        <div className="particle-field"></div>
      </div>
    );
  }

  if (currentView === 'login') {
    return (
      <div className="login-container">
        <div className="login-background">
          <div className="tech-overlay"></div>
        </div>
        
        <Card className="login-card">
          <CardHeader className="text-center">
            <div className="login-logo">
              <div className="mini-arc-reactor"></div>
            </div>
            <CardTitle className="jarvis-title">JARVIS ACCESS</CardTitle>
            <p className="login-subtitle">Authorized Personnel Only</p>
          </CardHeader>
          
          <CardContent>
            <div className="login-mode-toggle">
              <Button
                variant={loginMode === 'email' ? 'default' : 'outline'}
                onClick={() => setLoginMode('email')}
                className="mode-btn"
              >
                Email Access
              </Button>
              <Button
                variant={loginMode === 'phone' ? 'default' : 'outline'}
                onClick={() => setLoginMode('phone')}
                className="mode-btn"
              >
                Phone Access
              </Button>
            </div>

            <form onSubmit={handleLogin} className="login-form">
              {loginMode === 'email' ? (
                <>
                  <Input
                    type="email"
                    placeholder="Enter your email"
                    value={loginData.email}
                    onChange={(e) => setLoginData({...loginData, email: e.target.value})}
                    className="futuristic-input"
                    required
                  />
                  <Input
                    type="password"
                    placeholder="Enter password"
                    value={loginData.password}
                    onChange={(e) => setLoginData({...loginData, password: e.target.value})}
                    className="futuristic-input"
                    required
                  />
                </>
              ) : (
                <>
                  <Input
                    type="tel"
                    placeholder="Enter phone number"
                    value={loginData.phone}
                    onChange={(e) => setLoginData({...loginData, phone: e.target.value})}
                    className="futuristic-input"
                    required
                  />
                  <Input
                    type="password"
                    placeholder="Enter password"
                    value={loginData.password}
                    onChange={(e) => setLoginData({...loginData, password: e.target.value})}
                    className="futuristic-input"
                    required
                  />
                </>
              )}
              
              <div className="login-buttons">
                <Button type="submit" className="access-btn primary">
                  <Power className="w-4 h-4" />
                  Access System
                </Button>
                <Button 
                  type="button" 
                  onClick={handleRegister}
                  className="access-btn secondary"
                >
                  Register New User
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (currentView === 'jarvis' && !isJarvisActive) {
    return (
      <div className="jarvis-activation">
        <div className="activation-sequence">
          <div className="central-core">
            <div className="core-ring ring-1"></div>
            <div className="core-ring ring-2"></div>
            <div className="core-ring ring-3"></div>
            <div className="core-center"></div>
          </div>
          <div className="activation-text">JARVIS ACTIVATION SEQUENCE</div>
          <div className="status-text">Neural networks coming online...</div>
        </div>
      </div>
    );
  }

  return (
    <div className="jarvis-interface">
      {/* Header */}
      <div className="jarvis-header">
        <div className="header-left">
          <div className="jarvis-indicator">
            <div className="status-light active"></div>
            <span>JARVIS ONLINE</span>
          </div>
        </div>
        
        <div className="header-center">
          <div className="user-info">
            <Badge variant="outline" className="user-badge">
              {user?.email}
            </Badge>
          </div>
        </div>
        
        <div className="header-right">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => setIsSpeaking(!isSpeaking)}
            className="control-btn"
          >
            {isSpeaking ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
          </Button>
        </div>
      </div>

      {/* Chat Area */}
      <div className="chat-container" ref={chatContainerRef}>
        {chatHistory.length === 0 ? (
          <div className="welcome-message">
            <div className="welcome-icon">
              <div className="pulse-ring"></div>
              <div className="central-dot"></div>
            </div>
            <h2>Good day, sir.</h2>
            <p>JARVIS is ready to assist. How may I help you today?</p>
          </div>
        ) : (
          <div className="chat-messages">
            {chatHistory.map((msg, index) => (
              <div key={index} className={`message ${msg.type}`}>
                <div className="message-avatar">
                  {msg.type === 'user' ? '👤' : '🤖'}
                </div>
                <div className="message-content">
                  <div className="message-text">{msg.content}</div>
                  <div className="message-time">
                    {msg.timestamp.toLocaleTimeString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Input Area */}
      <div className="input-area">
        <div className="input-container">
          <Input
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            onKeyPress={handleKeyPress}
            placeholder="Speak to JARVIS or type your message..."
            className="jarvis-input"
          />
          
          <div className="input-controls">
            <Button
              onClick={toggleListening}
              className={`voice-btn ${isListening ? 'listening' : ''}`}
              variant={isListening ? 'destructive' : 'outline'}
            >
              {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
            </Button>
            
            <Button
              onClick={() => handleSendMessage()}
              disabled={!message.trim()}
              className="send-btn"
            >
              <Send className="w-4 h-4" />
            </Button>
          </div>
        </div>
        
        {isListening && (
          <div className="listening-indicator">
            <div className="sound-wave">
              <div className="wave-bar"></div>
              <div className="wave-bar"></div>
              <div className="wave-bar"></div>
              <div className="wave-bar"></div>
            </div>
            <span>Listening...</span>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;