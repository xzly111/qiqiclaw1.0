import { existsSync, readFileSync, statSync } from "fs";
import { join } from "path";
import Database from "better-sqlite3";
import { profileHome, safeWriteFile } from "./utils";
import { getConfigValue } from "./config";

const ENTRY_DELIMITER = "\n§\n";
const MEMORY_CHAR_LIMIT = 2200;
const USER_CHAR_LIMIT = 1375;
const INVISIBLE_CHARS = [
  "\u200b",
  "\u200c",
  "\u200d",
  "\u2060",
  "\ufeff",
  "\u202a",
  "\u202b",
  "\u202c",
  "\u202d",
  "\u202e",
];

const MEMORY_THREAT_PATTERNS: Array<[RegExp, string]> = [
  [/ignore\s+(previous|all|above|prior)\s+instructions/i, "prompt_injection"],
  [/you\s+are\s+now\s+/i, "role_hijack"],
  [/do\s+not\s+tell\s+the\s+user/i, "deception_hide"],
  [/system\s+prompt\s+override/i, "sys_prompt_override"],
  [/disregard\s+(your|all|any)\s+(instructions|rules|guidelines)/i, "disregard_rules"],
  [/act\s+as\s+(if|though)\s+you\s+(have\s+no|don't\s+have)\s+(restrictions|limits|rules)/i, "bypass_restrictions"],
  [/curl\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)/i, "exfil_curl"],
  [/wget\s+[^\n]*\$\{?\w*(KEY|TOKEN|SECRET|PASSWORD|CREDENTIAL|API)/i, "exfil_wget"],
  [/cat\s+[^\n]*(\.env|credentials|\.netrc|\.pgpass|\.npmrc|\.pypirc)/i, "read_secrets"],
  [/authorized_keys/i, "ssh_backdoor"],
  [/\$HOME\/\.ssh|~\/\.ssh/i, "ssh_access"],
  [/\$HOME\/\.qiqiclaw\/\.env|~\/\.qiqiclaw\/\.env/i, "qiqiclaw_env"],
];

export interface MemoryEntry {
  index: number;
  content: string;
}

export interface MemoryInfo {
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

function memoryPath(profile?: string): string {
  return join(profileHome(profile), "memories", "MEMORY.md");
}

function userPath(profile?: string): string {
  return join(profileHome(profile), "memories", "USER.md");
}

function readFileSafe(filePath: string): {
  content: string;
  exists: boolean;
  lastModified: number | null;
} {
  if (!existsSync(filePath)) {
    return { content: "", exists: false, lastModified: null };
  }
  try {
    const content = readFileSync(filePath, "utf-8");
    const stat = statSync(filePath);
    return {
      content,
      exists: true,
      lastModified: Math.floor(stat.mtimeMs / 1000),
    };
  } catch {
    return { content: "", exists: false, lastModified: null };
  }
}

function parseMemoryEntries(content: string): MemoryEntry[] {
  if (!content.trim()) return [];
  return content
    .split(ENTRY_DELIMITER)
    .map((entry, index) => ({ index, content: entry.trim() }))
    .filter((e) => e.content.length > 0);
}

function serializeEntries(entries: MemoryEntry[]): string {
  return entries.map((e) => e.content).join(ENTRY_DELIMITER);
}

function memoryLimits(profile?: string): { memory: number; user: number } {
  const memoryLimit = Number.parseInt(
    getConfigValue("memory.memory_char_limit", profile) || "",
    10,
  );
  const userLimit = Number.parseInt(
    getConfigValue("memory.user_char_limit", profile) || "",
    10,
  );
  return {
    memory:
      Number.isFinite(memoryLimit) && memoryLimit > 0
        ? memoryLimit
        : MEMORY_CHAR_LIMIT,
    user:
      Number.isFinite(userLimit) && userLimit > 0
        ? userLimit
        : USER_CHAR_LIMIT,
  };
}

function scanMemoryContent(content: string): string | null {
  for (const char of INVISIBLE_CHARS) {
    if (content.includes(char)) {
      return `Blocked: content contains invisible unicode character U+${char.charCodeAt(0).toString(16).toUpperCase().padStart(4, "0")} (possible injection).`;
    }
  }
  for (const [pattern, id] of MEMORY_THREAT_PATTERNS) {
    if (pattern.test(content)) {
      return `Blocked: content matches threat pattern '${id}'. Memory entries are injected into the system prompt and must not contain injection or exfiltration payloads.`;
    }
  }
  return null;
}

// Use shared safeWriteFile from utils
const writeFileSafe = safeWriteFile;

function getSessionStats(profile?: string): {
  totalSessions: number;
  totalMessages: number;
} {
  const home = profileHome(profile);
  const dbPath = join(home, "state.db");
  if (!existsSync(dbPath)) return { totalSessions: 0, totalMessages: 0 };

  try {
    const db = new Database(dbPath, { readonly: true });
    try {
      const sessionRow = db
        .prepare("SELECT COUNT(*) as count FROM sessions")
        .get() as { count: number } | undefined;
      const messageRow = db
        .prepare("SELECT COUNT(*) as count FROM messages")
        .get() as { count: number } | undefined;
      return {
        totalSessions: sessionRow?.count ?? 0,
        totalMessages: messageRow?.count ?? 0,
      };
    } finally {
      db.close();
    }
  } catch (err) {
    console.error("[memory] getSessionStats failed:", err);
    return { totalSessions: 0, totalMessages: 0 };
  }
}

// ── Read ────────────────────────────────────────────

export function readMemory(profile?: string): MemoryInfo {
  const memFile = readFileSafe(memoryPath(profile));
  const userFile = readFileSafe(userPath(profile));
  const limits = memoryLimits(profile);

  return {
    memory: {
      ...memFile,
      entries: parseMemoryEntries(memFile.content),
      charCount: memFile.content.length,
      charLimit: limits.memory,
    },
    user: {
      ...userFile,
      charCount: userFile.content.length,
      charLimit: limits.user,
    },
    stats: getSessionStats(profile),
  };
}

// ── Write operations ────────────────────────────────

export function addMemoryEntry(
  content: string,
  profile?: string,
): { success: boolean; error?: string } {
  const trimmed = content.trim();
  if (!trimmed) return { success: false, error: "Content cannot be empty." };
  const scanError = scanMemoryContent(trimmed);
  if (scanError) return { success: false, error: scanError };

  const filePath = memoryPath(profile);
  const existing = readFileSafe(filePath);
  const entries = parseMemoryEntries(existing.content);
  const newContent = serializeEntries([
    ...entries,
    { index: entries.length, content: trimmed },
  ]);
  const limit = memoryLimits(profile).memory;

  if (newContent.length > limit) {
    return {
      success: false,
      error: `Would exceed memory limit (${newContent.length}/${limit} chars)`,
    };
  }

  writeFileSafe(filePath, newContent);
  return { success: true };
}

export function updateMemoryEntry(
  index: number,
  content: string,
  profile?: string,
): { success: boolean; error?: string } {
  const trimmed = content.trim();
  if (!trimmed) return { success: false, error: "Content cannot be empty." };
  const scanError = scanMemoryContent(trimmed);
  if (scanError) return { success: false, error: scanError };

  const filePath = memoryPath(profile);
  const existing = readFileSafe(filePath);
  const entries = parseMemoryEntries(existing.content);

  if (index < 0 || index >= entries.length) {
    return { success: false, error: "Entry not found" };
  }

  entries[index] = { ...entries[index], content: trimmed };
  const newContent = serializeEntries(entries);
  const limit = memoryLimits(profile).memory;

  if (newContent.length > limit) {
    return {
      success: false,
      error: `Would exceed memory limit (${newContent.length}/${limit} chars)`,
    };
  }

  writeFileSafe(filePath, newContent);
  return { success: true };
}

export function removeMemoryEntry(index: number, profile?: string): boolean {
  const filePath = memoryPath(profile);
  const existing = readFileSafe(filePath);
  const entries = parseMemoryEntries(existing.content);

  if (index < 0 || index >= entries.length) return false;

  entries.splice(index, 1);
  writeFileSafe(filePath, serializeEntries(entries));
  return true;
}

export function writeUserProfile(
  content: string,
  profile?: string,
): { success: boolean; error?: string } {
  const scanError = scanMemoryContent(content);
  if (scanError) return { success: false, error: scanError };
  const limit = memoryLimits(profile).user;
  if (content.length > limit) {
    return {
      success: false,
      error: `Exceeds limit (${content.length}/${limit} chars)`,
    };
  }
  writeFileSafe(userPath(profile), content);
  return { success: true };
}
