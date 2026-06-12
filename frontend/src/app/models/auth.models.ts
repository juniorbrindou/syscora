export type Role = 'admin' | 'comptable' | 'manager';

export interface User {
  id: number; email: string; full_name: string; role: Role; is_active: boolean; created_at: string;
  permissions?: string[];
}
export interface LoginResponse { user: User; }
/** @deprecated JWT transporté uniquement via cookie HttpOnly */
export interface Token { access_token: string; token_type: string; user: User; }
export interface LoginRequest { email: string; password: string; }

export interface TenantInfo {
  slug: string;
  name: string;
  plan: 'PCG' | 'SYSCOHADA';
  status: 'active' | 'suspended' | 'trial' | 'archived';
}

export interface TenantListResponse {
  tenants: TenantInfo[];
}

export interface TenantInfoResponse {
  slug: string;
  name: string;
  plan: 'PCG' | 'SYSCOHADA';
  status: string;
  expires_at?: string | null;
}

export type ActionAudit = 'CREATE' | 'UPDATE' | 'DELETE' | 'LOGIN' | 'LOGOUT' | 'EXPORT';

export interface AuditLog {
  id: number;
  user_id?: number;
  user_email?: string;
  action: ActionAudit;
  resource_type: string;
  resource_id?: string;
  details?: string;
  ip_address?: string;
  created_at: string;
}
