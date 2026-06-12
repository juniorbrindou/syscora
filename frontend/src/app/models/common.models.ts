export interface PaginationMeta { total: number; skip: number; limit: number; }
export interface ApiResponse<T> { success: boolean; data: T; message?: string; }
export interface PaginatedResponse<T> { success: boolean; data: T[]; meta: PaginationMeta; message?: string; }
export interface ErrorDetail { code: string; detail?: string; }
export interface ErrorResponse { success: boolean; data: null; message: string; error?: ErrorDetail; trace_id?: string; }

export interface MenuOptions { can_read: boolean; can_write?: boolean; can_delete?: boolean; }
export interface MenuItem { label: string; uri?: string; icon: string; ref: string; options?: MenuOptions; sub_menu?: MenuItem[]; }

export type ExportFormat = 'xlsx' | 'csv';
