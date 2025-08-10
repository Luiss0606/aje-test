import { create } from 'zustand';
import { chatbotAPI, ChatMessage, ChatResponse } from '@/services/api';
import toast from 'react-hot-toast';

interface ChatState {
  messages: ChatMessage[];
  conversationId: string | null;
  isLoading: boolean;
  error: string | null;
  stats: {
    knowledge: number;
    products: number;
    visual: number;
    total: number;
  } | null;

  // Actions
  sendMessage: (content: string, includeImages?: boolean) => Promise<void>;
  clearMessages: () => void;
  loadConversation: (conversationId: string) => Promise<void>;
  loadStats: () => Promise<void>;
  setConversationId: (id: string | null) => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  messages: [],
  conversationId: null,
  isLoading: false,
  error: null,
  stats: null,

  sendMessage: async (content: string, includeImages: boolean = true) => {
    const { conversationId, messages } = get();
    
    // Add user message immediately
    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content,
      timestamp: new Date(),
    };

    set({ 
      messages: [...messages, userMessage],
      isLoading: true,
      error: null 
    });

    try {
      // Send to API
      const response: ChatResponse = await chatbotAPI.sendMessage({
        message: content,
        conversation_id: conversationId || undefined,
        include_images: includeImages,
      });

      // Add assistant response
      const assistantMessage: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: response.response_text,
        timestamp: new Date(),
        confidence: response.confidence_score,
        sources: response.sources,
        visuals: response.supporting_visuals,
      };

      set((state) => ({
        messages: [...state.messages, assistantMessage],
        conversationId: response.conversation_id,
        isLoading: false,
      }));

      // Store conversation ID
      if (!conversationId && response.conversation_id) {
        localStorage.setItem('conversationId', response.conversation_id);
      }

    } catch (error: any) {
      console.error('Error sending message:', error);
      toast.error('Error al enviar el mensaje');
      
      set({ 
        isLoading: false,
        error: error.message || 'Error al procesar el mensaje'
      });
    }
  },

  clearMessages: () => {
    const { conversationId } = get();
    
    if (conversationId) {
      // Clear on server
      chatbotAPI.clearConversation(conversationId).catch(console.error);
      localStorage.removeItem('conversationId');
    }

    set({ 
      messages: [], 
      conversationId: null,
      error: null 
    });
  },

  loadConversation: async (conversationId: string) => {
    set({ isLoading: true, error: null });

    try {
      const data = await chatbotAPI.getConversationHistory(conversationId);
      
      // Convert history to messages
      const messages: ChatMessage[] = [];
      data.history.forEach((item: any) => {
        messages.push({
          id: `user-${item.timestamp}`,
          role: 'user',
          content: item.query,
          timestamp: new Date(item.timestamp),
        });
        messages.push({
          id: `assistant-${item.timestamp}`,
          role: 'assistant',
          content: item.response,
          timestamp: new Date(item.timestamp),
        });
      });

      set({ 
        messages,
        conversationId,
        isLoading: false 
      });

    } catch (error: any) {
      console.error('Error loading conversation:', error);
      toast.error('Error al cargar la conversación');
      
      set({ 
        isLoading: false,
        error: error.message || 'Error al cargar la conversación'
      });
    }
  },

  loadStats: async () => {
    try {
      const stats = await chatbotAPI.getStats();
      set({ stats });
    } catch (error) {
      console.error('Error loading stats:', error);
    }
  },

  setConversationId: (id: string | null) => {
    set({ conversationId: id });
    if (id) {
      localStorage.setItem('conversationId', id);
    } else {
      localStorage.removeItem('conversationId');
    }
  },
}));

