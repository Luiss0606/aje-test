import React, { useMemo, useState } from 'react';
import { motion } from 'framer-motion';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import remarkBreaks from 'remark-breaks';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { User, Bot, Copy, Check, Image as ImageIcon, FileText, ChevronDown, ChevronUp } from 'lucide-react';
import { ChatMessage } from '@/services/api';
import { format } from 'date-fns';
import { es } from 'date-fns/locale';
import { toMarkdown } from '@/utils/markdownFormat';

interface MessageBubbleProps {
  message: ChatMessage;
  isLast: boolean;
}

const MessageBubble: React.FC<MessageBubbleProps> = ({ message, isLast }) => {
  const [copied, setCopied] = useState(false);
  const [showSources, setShowSources] = useState(false);
  const [showVisuals, setShowVisuals] = useState(true);

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const isUser = message.role === 'user';

  const renderedContent = useMemo(() => {
    // Only transform assistant messages; keep user as typed
    if (isUser) return message.content;
    return toMarkdown(message.content || '');
  }, [isUser, message.content]);

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className={`mb-6 flex ${isUser ? 'justify-end' : 'justify-start'}`}
    >
      <div className={`flex gap-3 max-w-3xl ${isUser ? 'flex-row-reverse' : ''}`}>
        {/* Avatar */}
        <div className={`flex-shrink-0 ${isUser ? 'ml-2' : 'mr-2'}`}>
          <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
            isUser 
              ? 'bg-gradient-to-br from-blue-500 to-blue-600' 
              : 'bg-gradient-to-br from-aje-red to-aje-orange'
          }`}>
            {isUser ? (
              <User className="w-6 h-6 text-white" />
            ) : (
              <Bot className="w-6 h-6 text-white" />
            )}
          </div>
        </div>

        {/* Message Content */}
        <div className="flex-1">
          <div className={`rounded-2xl px-4 py-3 ${
            isUser
              ? 'bg-gradient-to-r from-blue-500 to-blue-600 text-white'
              : 'bg-white shadow-sm border border-gray-100'
          }`}>
            {/* Message Text */}
            <div className={`prose prose-sm max-w-none ${isUser ? 'prose-invert' : ''}`}>
              <ReactMarkdown
                remarkPlugins={[remarkGfm, remarkBreaks]}
                components={{
                  code({ node, className, children, ...props }) {
                    const inline = !className;
                    const match = /language-(\w+)/.exec(className || '');
                    
                    return !inline && match ? (
                      <SyntaxHighlighter
                        style={oneDark}
                        language={match[1]}
                        PreTag="div"
                        {...props}
                      >
                        {String(children).replace(/\n$/, '')}
                      </SyntaxHighlighter>
                    ) : (
                      <code className={className} {...props}>
                        {children}
                      </code>
                    );
                  },
                }}
              >
                {renderedContent}
              </ReactMarkdown>
            </div>
          </div>

          {/* Visual Content */}
          {!isUser && message.visuals && message.visuals.length > 0 && (
            <div className="mt-3">
              <button
                onClick={() => setShowVisuals(!showVisuals)}
                className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-800 transition-colors"
              >
                <ImageIcon className="w-4 h-4" />
                <span>{message.visuals.length} imagen(es) relacionada(s)</span>
                {showVisuals ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </button>

              {showVisuals && (
                <div className="mt-2 grid grid-cols-1 md:grid-cols-2 gap-3">
                  {message.visuals.map((visual) => (
                    <div
                      key={visual.visual_id}
                      className="bg-white rounded-lg border border-gray-200 p-3 hover:shadow-md transition-shadow"
                    >
                      {visual.image_path && (
                        <img
                          src={visual.image_path}
                          alt={visual.description}
                          className="w-full h-32 object-cover rounded mb-2"
                        />
                      )}
                      <p className="text-xs text-gray-600 line-clamp-2">
                        {visual.description}
                      </p>
                      {visual.product_info && (
                        <div className="mt-2 flex flex-wrap gap-1">
                          <span className="px-2 py-1 bg-aje-blue/10 text-aje-blue text-xs rounded-full">
                            {visual.product_info.marca}
                          </span>
                          <span className="px-2 py-1 bg-aje-green/10 text-aje-green text-xs rounded-full">
                            {visual.product_info.sabor}
                          </span>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Sources */}
          {!isUser && message.sources && message.sources.length > 0 && (
            <div className="mt-3">
              <button
                onClick={() => setShowSources(!showSources)}
                className="flex items-center gap-2 text-sm text-gray-600 hover:text-gray-800 transition-colors"
              >
                <FileText className="w-4 h-4" />
                <span>{message.sources.length} fuente(s)</span>
                {showSources ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              </button>

              {showSources && (
                <div className="mt-2 space-y-1">
                  {message.sources.map((source, index) => (
                    <div
                      key={index}
                      className="flex items-center gap-2 text-xs text-gray-500 bg-gray-50 rounded px-2 py-1"
                    >
                      <FileText className="w-3 h-3" />
                      <span>
                        {source.source} 
                        {source.page && ` - Página ${source.page}`}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Metadata */}
          <div className="mt-2 flex items-center gap-3 text-xs text-gray-500">
            <span>
              {format(message.timestamp, 'HH:mm', { locale: es })}
            </span>
            {!isUser && (
              <button
                onClick={handleCopy}
                className="flex items-center gap-1 hover:text-gray-700 transition-colors"
              >
                {copied ? (
                  <>
                    <Check className="w-3 h-3" />
                    <span>Copiado</span>
                  </>
                ) : (
                  <>
                    <Copy className="w-3 h-3" />
                    <span>Copiar</span>
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      </div>
    </motion.div>
  );
};

export default MessageBubble;

