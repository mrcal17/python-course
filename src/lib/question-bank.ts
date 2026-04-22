import type { Question } from '../components/quiz/types';
import { getModuleProgress } from './progress';

function shuffle<T>(items: T[]): T[] {
  const arr = items.slice();
  for (let i = arr.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [arr[i], arr[j]] = [arr[j], arr[i]];
  }
  return arr;
}

export function selectQuestions(moduleId: string, bank: Question[], count: number): Question[] {
  if (count <= 0 || bank.length === 0) return [];
  if (bank.length <= count) return shuffle(bank);

  const seen = getModuleProgress(moduleId).seen;
  const unseen: Question[] = [];
  const seenQs: Question[] = [];
  for (const q of bank) {
    if (seen.has(q.id)) seenQs.push(q);
    else unseen.push(q);
  }

  const shuffledUnseen = shuffle(unseen);
  if (shuffledUnseen.length >= count) {
    return shuffledUnseen.slice(0, count);
  }

  const shuffledSeen = shuffle(seenQs);
  const needed = count - shuffledUnseen.length;
  return shuffledUnseen.concat(shuffledSeen.slice(0, needed));
}
