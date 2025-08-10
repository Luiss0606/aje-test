import React, { useEffect } from 'react';
import { Toaster } from 'react-hot-toast';
import ChatInterface from './components/ChatInterface';
import { useChatStore } from './stores/chatStore';

function App() {
  const { setConversationId } = useChatStore();

  useEffect(() => {
    // Load conversation ID from localStorage if exists
    const savedConversationId = localStorage.getItem('conversationId');
    if (savedConversationId) {
      setConversationId(savedConversationId);
    }
  }, [setConversationId]);

  return (
    <div className="App">
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: {
            background: '#363636',
            color: '#fff',
          },
          success: {
            style: {
              background: '#10b981',
            },
          },
          error: {
            style: {
              background: '#ef4444',
            },
          },
        }}
      />
      <ChatInterface />
    </div>
  );
}

export default App;

