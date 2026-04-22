import { useEffect, useState } from 'react';
import { getCompletedSections, isModuleComplete } from '../lib/progress';

interface Section {
  slug: string;
  title: string;
  order: number;
}

interface Props {
  moduleSlug: string;
  sections: Section[];
}

export default function ModuleTOC({ moduleSlug, sections }: Props): JSX.Element {
  const [completed, setCompleted] = useState<Set<string>>(new Set());
  const [quizDone, setQuizDone] = useState(false);

  useEffect(() => {
    setCompleted(getCompletedSections(moduleSlug));
    setQuizDone(isModuleComplete(moduleSlug));
  }, [moduleSlug]);

  return (
    <ol className="space-y-2">
      {sections.map((s) => {
        const isDone = completed.has(s.slug);
        return (
          <li key={s.slug} className="flex items-center gap-3">
            <span
              className={
                'inline-flex items-center justify-center w-6 h-6 rounded-full text-xs font-mono ' +
                (isDone
                  ? 'bg-green-700 text-white'
                  : 'bg-neutral-800 text-neutral-400 border border-neutral-700')
              }
              aria-label={isDone ? 'complete' : 'not yet read'}
            >
              {isDone ? '✓' : s.order}
            </span>
            <a
              href={`/modules/${moduleSlug}/${s.slug}`}
              className="text-neutral-200 hover:text-white"
            >
              {s.title}
            </a>
          </li>
        );
      })}
      <li className="flex items-center gap-3 pt-3 border-t border-neutral-800 mt-3">
        <span
          className={
            'inline-flex items-center justify-center w-6 h-6 rounded-full text-xs font-mono ' +
            (quizDone
              ? 'bg-green-700 text-white'
              : 'bg-neutral-800 text-neutral-400 border border-neutral-700')
          }
        >
          {quizDone ? '✓' : 'Q'}
        </span>
        <a href={`/modules/${moduleSlug}/quiz`} className="text-neutral-200 hover:text-white">
          Module quiz
        </a>
      </li>
    </ol>
  );
}
