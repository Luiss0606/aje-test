import axios from 'axios';

// Create axios instance with default config
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized
      localStorage.removeItem('token');
      window.location.href = '/';
    }
    return Promise.reject(error);
  }
);

// Types
export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  confidence?: number;
  sources?: any[];
  visuals?: Visual[];
}

export interface Visual {
  visual_id: string;
  image_path?: string;
  relevance_score: number;
  description: string;
  metadata?: any;
  product_info?: ProductInfo;
}

export interface ProductInfo {
  marca: string;
  sabor: string;
  presentacion: string;
}

export interface ChatRequest {
  message: string;
  conversation_id?: string;
  include_images?: boolean;
}

export interface ChatResponse {
  response_text: string;
  confidence_score: number;
  sources: any[];
  supporting_visuals?: Visual[];
  suggested_follow_ups: string[];
  conversation_id: string;
}

export interface ProcessingStatus {
  task_id: string;
  status: 'processing' | 'completed' | 'failed';
  message: string;
  progress?: number;
  result?: any;
}

export interface CollectionStats {
  knowledge: number;
  products: number;
  visual: number;
  total: number;
}

// API Service
class ChatbotAPI {
  // Chat endpoints
  async sendMessage(request: ChatRequest): Promise<ChatResponse> {
    const response = await api.post<ChatResponse>('/chat', request);
    return response.data;
  }

  async getConversationHistory(conversationId: string): Promise<any> {
    const response = await api.get(`/conversation/${conversationId}`);
    return response.data;
  }

  async clearConversation(conversationId: string): Promise<void> {
    await api.delete(`/conversation/${conversationId}`);
  }

  // Upload endpoints
  async uploadPDF(file: File): Promise<{ task_id: string; filename: string; message: string }> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await api.post('/upload/pdf', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  async uploadImages(files: File[]): Promise<{ task_id: string; images_count: number; message: string }> {
    const formData = new FormData();
    files.forEach((file) => {
      formData.append('files', file);
    });

    const response = await api.post('/upload/images', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  }

  // Processing endpoints
  async getProcessingStatus(taskId: string): Promise<ProcessingStatus> {
    const response = await api.get<ProcessingStatus>(`/processing/status/${taskId}`);
    return response.data;
  }

  async processSamplePDF(): Promise<{ task_id: string; message: string }> {
    const response = await api.post('/process/sample-pdf');
    return response.data;
  }

  async processSampleImages(): Promise<{ task_id: string; message: string }> {
    const response = await api.post('/process/sample-images');
    return response.data;
  }

  // Stats endpoint
  async getStats(): Promise<CollectionStats> {
    const response = await api.get<CollectionStats>('/stats');
    return response.data;
  }

  // Health check
  async healthCheck(): Promise<{ status: string }> {
    const response = await api.get('/health');
    return response.data;
  }
}

export const chatbotAPI = new ChatbotAPI();
export default api;

