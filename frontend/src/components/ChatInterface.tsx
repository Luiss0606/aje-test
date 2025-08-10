import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Paperclip, Trash2, Download, Info, Sparkles } from 'lucide-react';
import { useChatStore } from '@/stores/chatStore';
import MessageBubble from './MessageBubble';
import PdfUpload from './PdfUpload';
import ProductImagesUpload from './ProductImagesUpload';
import SuggestedQuestions from './SuggestedQuestions';
import TypingIndicator from './TypingIndicator';
import toast from 'react-hot-toast';

const ChatInterface: React.FC = () => {
  const [input, setInput] = useState('');
  const [showPdfUpload, setShowPdfUpload] = useState(false);
  const [showImagesUpload, setShowImagesUpload] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const { messages, isLoading, sendMessage, clearMessages, stats, loadStats } = useChatStore();

  useEffect(() => {
    loadStats();
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const message = input.trim();
    setInput('');
    await sendMessage(message);
  };

  const handleKeyPress = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleClearChat = () => {
    if (messages.length > 0) {
      if (window.confirm('¿Estás seguro de que quieres limpiar el chat?')) {
        clearMessages();
        toast.success('Chat limpiado');
      }
    }
  };

  const handleSuggestedQuestion = (question: string) => {
    setInput(question);
    inputRef.current?.focus();
  };

  return (
    <div className="flex flex-col h-screen bg-gradient-to-br from-gray-50 to-gray-100">
      {/* Header */}
      <header className="glass-effect px-6 py-4 shadow-sm">
        <div className="max-w-6xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-gradient-to-br from-aje-red to-aje-orange rounded-full flex items-center justify-center">
              <Sparkles className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-xl font-bold gradient-text">AJE Chatbot</h1>
              <p className="text-xs text-gray-600">Asistente Inteligente</p>
            </div>
          </div>

          <div className="flex items-center gap-4">
            {stats && (
              <div className="hidden md:flex items-center gap-4 text-sm">
                <div className="flex items-center gap-2">
                  <Info className="w-4 h-4 text-gray-500" />
                  <span className="text-gray-600">
                    {stats.total} documentos indexados
                  </span>
                </div>
              </div>
            )}
            
            <button
              onClick={handleClearChat}
              className="p-2 hover:bg-gray-200 rounded-lg transition-colors"
              title="Limpiar chat"
            >
              <Trash2 className="w-5 h-5 text-gray-600" />
            </button>
          </div>
        </div>
      </header>

      {/* Messages Area */}
      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-4xl mx-auto">
          {messages.length === 0 ? (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="text-center py-12"
            >
              <div className="mb-8">
                <div className="w-24 h-24 mx-auto mb-4 bg-gradient-to-br from-aje-blue to-aje-green rounded-full flex items-center justify-center float-animation">
                  <Sparkles className="w-12 h-12 text-white" />
                </div>
                <h2 className="text-2xl font-bold text-gray-800 mb-2">
                  ¡Hola! Soy tu asistente AJE
                </h2>
                <p className="text-gray-600 max-w-md mx-auto">
                  Puedo responder preguntas sobre la estrategia de internacionalización de AJE 
                  y sus productos como Big Cola, Sporade, Bio Amayu y más.
                </p>
              </div>

              <SuggestedQuestions onSelect={handleSuggestedQuestion} />
            </motion.div>
          ) : (
            <AnimatePresence>
              {messages.map((message, index) => (
                <MessageBubble
                  key={message.id}
                  message={message}
                  isLast={index === messages.length - 1}
                />
              ))}
            </AnimatePresence>
          )}

          {isLoading && <TypingIndicator />}
          
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input Area */}
      <div className="glass-effect border-t border-gray-200 px-4 py-4">
        <div className="max-w-4xl mx-auto">
          {/* Upload panels */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-4">
            <AnimatePresence>
              {showPdfUpload && (
                <motion.div
                  key="pdf"
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                >
                  <PdfUpload onClose={() => setShowPdfUpload(false)} />
                </motion.div>
              )}
            </AnimatePresence>
            <AnimatePresence>
              {showImagesUpload && (
                <motion.div
                  key="images"
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                >
                  <ProductImagesUpload onClose={() => setShowImagesUpload(false)} />
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Input Form */}
          <div className="flex gap-2 items-end">
            <div className="flex items-center gap-2">
              <button
                onClick={() => setShowPdfUpload((v) => !v)}
                className="px-3 py-2 hover:bg-gray-100 rounded-lg transition-colors text-sm border border-gray-200"
                title="Subir PDF"
              >
                PDF
              </button>
              <button
                onClick={() => setShowImagesUpload((v) => !v)}
                className="px-3 py-2 hover:bg-gray-100 rounded-lg transition-colors text-sm border border-gray-200"
                title="Subir Imágenes"
              >
                Imágenes
              </button>
            </div>

            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Escribe tu pregunta aquí..."
                disabled={isLoading}
                rows={1}
                className="w-full px-4 py-3 pr-12 rounded-xl border border-gray-300 focus:border-aje-blue focus:outline-none resize-none transition-all"
                style={{
                  minHeight: '48px',
                  maxHeight: '120px',
                }}
              />
              <button
                onClick={handleSend}
                disabled={!input.trim() || isLoading}
                className={`absolute right-2 bottom-2 p-2 rounded-lg transition-all ${
                  input.trim() && !isLoading
                    ? 'bg-gradient-to-r from-aje-blue to-aje-green text-white hover:shadow-lg'
                    : 'bg-gray-200 text-gray-400 cursor-not-allowed'
                }`}
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </div>

          <p className="text-xs text-gray-500 mt-2 text-center">
            Presiona Enter para enviar, Shift+Enter para nueva línea
          </p>
        </div>
      </div>
    </div>
  );
};

export default ChatInterface;

