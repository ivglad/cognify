// Статус обработки RAG
export type RagStatus = 
  | 'queued' 
  | 'converted' 
  | 'chunked' 
  | 'embedded' 
  | 'indexed' 
  | 'retrying' 
  | 'error';

// Роль для ограничения доступа
export interface Role {
  id: number;
  name: string;
  tenant_id?: number | null;
  tenant_name?: string | null;
}

// Владелец документа
export interface DocumentUser {
  id: number;
  name: string;
}

// Документ
export interface Document {
  id: number;
  name: string;
  user_id: number;
  user: DocumentUser;
  tenant_id: number;
  content_hash: string;
  rag_document_id: string | null;
  rag_job_id: string | null;
  rag_status: RagStatus;
  rag_error: string | null;
  rag_indexed_at: string | null;
  roles: Role[];
  permissions: Role[];
  file_name: string | null;
  file_url: string;
  created_at: string;
}

// DTO для загрузки документа
export interface UploadDocumentDto {
  file: File;
  name?: string;
  tenant_id?: number;
  roles?: number[];
  permissions?: number[];
}

export interface UploadDocumentsBatchDto {
  files: File[];
  tenant_id?: number;
  roles?: number[];
  permissions?: number[];
}

export interface BatchUploadRejectedItem {
  file_name: string;
  reason: string;
}

export interface BatchUploadSummary {
  total: number;
  accepted: number;
  rejected: number;
}

export interface BatchUploadResponse {
  batch_id: number;
  status: 'processing' | 'completed' | 'error';
  summary: BatchUploadSummary;
  documents: Document[];
  rejected: BatchUploadRejectedItem[];
}

export interface BatchUploadProgress {
  total: number;
  queued: number;
  processing: number;
  indexed: number;
  error: number;
}

export interface BatchUploadStatusResponse {
  batch_id: number;
  status: 'processing' | 'completed' | 'error';
  summary: BatchUploadSummary;
  progress: BatchUploadProgress;
  documents: Document[];
}

// DTO для обновления документа
export interface UpdateDocumentDto {
  name?: string;
  roles?: number[];
  permissions?: number[];
}

// Параметры списка документов
export interface DocumentsListParams {
  page?: number;
  per_page?: number;
  search?: string;
  sort?: string;
  tenant_id?: number;
}

// Пагинированный ответ
export interface PaginatedResponse<T> {
  data: T[];
  meta: {
    current_page: number;
    last_page: number;
    per_page: number;
    total: number;
  };
}
