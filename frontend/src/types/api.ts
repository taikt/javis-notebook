export interface User {
    id: string;
    email: string;
    google_id: string | null;
    display_name: string | null;
    avatar_url: string | null;
    is_verified: boolean;
    created_at: string;
  }
  
  export interface Notebook {
    id: string;
    user_id: string;
    title: string;
    description: string | null;
    emoji: string | null;
    is_featured: boolean;
    created_at: string;
    updated_at: string;
  }
  
  export interface Source {
    id: string;
    notebook_id: string;
    file_name: string;
    file_type: string;
    file_size: number | null;
    file_url: string;
    status: 'pending' | 'processing' | 'completed' | 'failed';
    index_name: string | null;
    chunk_count: number | null;
    error_message: string | null;
    created_at: string;
    updated_at: string;
  }
  
  export interface Conversation {
    id: string;
    notebook_id: string;
    title: string | null;
    created_at: string;
    updated_at: string;
  }
  
  export interface Message {
    id: string;
    conversation_id: string;
    role: 'user' | 'assistant';
    content: string;
    metadata_json: Record<string, any> | null;
    created_at: string;
  }
  
  export interface ChatRequest {
    question: string;
    conversation_id?: string;
  }
  
  export interface ChatResponse {
    answer: string;
    sources: Array<{
      source_id: string;
      file_name: string;
      relevance_score: number;
    }>;
    conversation_id: string;
    message_id: string;
  }
  
  export interface Settings {
    copilot_token: string | null;
  }