export interface ApiErrorDetail {
  code: string;
  message: string;
  details?: unknown;
}

export interface ApiErrorResponse {
  success: false;
  error: ApiErrorDetail;
  timestamp: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  timestamp: string;
}

export interface ReadinessChecks {
  ml_stack: {
    status: string;
    pandas: string;
    numpy: string;
    scikit_learn: string;
  };
  database: {
    status: string;
    configured: boolean;
  };
  supabase: {
    status: string;
    configured: boolean;
  };
}

export interface ReadinessResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  timestamp: string;
  checks: ReadinessChecks;
}
