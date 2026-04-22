export interface ModuleProgress {
  correct: Set<string>;
  seen: Set<string>;
  sections: Set<string>;
  complete: boolean;
}

interface StoredProgress {
  correct: string[];
  seen: string[];
  sections: string[];
  complete: boolean;
}

const KEY_PREFIX = 'python-course:progress:';

function keyFor(moduleId: string): string {
  return `${KEY_PREFIX}${moduleId}`;
}

function emptyProgress(): ModuleProgress {
  return {
    correct: new Set<string>(),
    seen: new Set<string>(),
    sections: new Set<string>(),
    complete: false,
  };
}

function isBrowser(): boolean {
  return typeof window !== 'undefined' && typeof window.localStorage !== 'undefined';
}

function readStored(moduleId: string): ModuleProgress {
  if (!isBrowser()) return emptyProgress();
  try {
    const raw = window.localStorage.getItem(keyFor(moduleId));
    if (!raw) return emptyProgress();
    const parsed = JSON.parse(raw) as Partial<StoredProgress>;
    const strList = (v: unknown): string[] =>
      Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : [];
    return {
      correct: new Set(strList(parsed.correct)),
      seen: new Set(strList(parsed.seen)),
      sections: new Set(strList(parsed.sections)),
      complete: typeof parsed.complete === 'boolean' ? parsed.complete : false,
    };
  } catch {
    return emptyProgress();
  }
}

function writeStored(moduleId: string, progress: ModuleProgress): void {
  if (!isBrowser()) return;
  const stored: StoredProgress = {
    correct: Array.from(progress.correct),
    seen: Array.from(progress.seen),
    sections: Array.from(progress.sections),
    complete: progress.complete,
  };
  try {
    window.localStorage.setItem(keyFor(moduleId), JSON.stringify(stored));
  } catch {
    // localStorage quota or access denied — fail silently
  }
}

export function getModuleProgress(moduleId: string): ModuleProgress {
  return readStored(moduleId);
}

export function markQuestionSeen(moduleId: string, questionId: string): void {
  if (!isBrowser()) return;
  const progress = readStored(moduleId);
  if (progress.seen.has(questionId)) return;
  progress.seen.add(questionId);
  writeStored(moduleId, progress);
}

export function markQuestionCorrect(moduleId: string, questionId: string): void {
  if (!isBrowser()) return;
  const progress = readStored(moduleId);
  if (progress.seen.has(questionId) && progress.correct.has(questionId)) return;
  progress.seen.add(questionId);
  progress.correct.add(questionId);
  writeStored(moduleId, progress);
}

export function markSectionComplete(moduleId: string, sectionId: string): void {
  if (!isBrowser()) return;
  const progress = readStored(moduleId);
  if (progress.sections.has(sectionId)) return;
  progress.sections.add(sectionId);
  writeStored(moduleId, progress);
}

export function isSectionComplete(moduleId: string, sectionId: string): boolean {
  if (!isBrowser()) return false;
  return readStored(moduleId).sections.has(sectionId);
}

export function getCompletedSections(moduleId: string): Set<string> {
  return readStored(moduleId).sections;
}

export function markModuleComplete(moduleId: string): void {
  if (!isBrowser()) return;
  const progress = readStored(moduleId);
  if (progress.complete) return;
  progress.complete = true;
  writeStored(moduleId, progress);
}

export function isModuleComplete(moduleId: string): boolean {
  if (!isBrowser()) return false;
  return readStored(moduleId).complete;
}

export function isModuleUnlocked(moduleId: string, prereqs: string[]): boolean {
  if (prereqs.length === 0) return true;
  if (!isBrowser()) return false;
  return prereqs.every((id) => readStored(id).complete);
}

export function resetModule(moduleId: string): void {
  if (!isBrowser()) return;
  try {
    window.localStorage.removeItem(keyFor(moduleId));
  } catch {
    // fail silently
  }
}
