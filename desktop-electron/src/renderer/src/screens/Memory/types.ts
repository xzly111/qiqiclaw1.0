export interface MemoryEntry {
  index: number;
  content: string;
}

export interface MemoryData {
  memory: {
    content: string;
    exists: boolean;
    lastModified: number | null;
    entries: MemoryEntry[];
    charCount: number;
    charLimit: number;
  };
  user: {
    content: string;
    exists: boolean;
    lastModified: number | null;
    charCount: number;
    charLimit: number;
  };
  stats: { totalSessions: number; totalMessages: number };
}

export interface MemoryProviderInfo {
  name: string;
  description: string;
  installed: boolean;
  active: boolean;
  envVars: string[];
  available?: boolean;
  setupHint?: string;
}

export interface MemoryStatus {
  active_provider: string;
  providers: Array<{
    name: string;
    setup_hint: string;
    available: boolean;
    fields: Array<{
      key: string;
      description: string;
      secret: boolean;
      env_var: string;
      url: string;
      choices: string[];
      default: unknown;
      when: Record<string, unknown> | null;
    }>;
    has_post_setup: boolean;
  }>;
}

export type MemoryTab = "entries" | "profile" | "providers" | "soul";
