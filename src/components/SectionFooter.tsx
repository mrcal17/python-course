import { useEffect, useState } from 'react';
import { isSectionComplete, markSectionComplete } from '../lib/progress';

interface Link { slug: string; title: string; }

interface Props {
  moduleSlug: string;
  sectionSlug: string;
  prevLink: Link | null;
  nextLink: Link | null;
  isLast: boolean;
}

export default function SectionFooter({
  moduleSlug,
  sectionSlug,
  prevLink,
  nextLink,
  isLast,
}: Props): JSX.Element {
  const [done, setDone] = useState(false);

  useEffect(() => {
    setDone(isSectionComplete(moduleSlug, sectionSlug));
  }, [moduleSlug, sectionSlug]);

  const handleMark = (): void => {
    markSectionComplete(moduleSlug, sectionSlug);
    setDone(true);
  };

  return (
    <div className="mt-12 border-t border-neutral-800 pt-6">
      <div className="mb-6 flex items-center gap-3">
        <button
          type="button"
          onClick={handleMark}
          disabled={done}
          className="bg-green-700 hover:bg-green-600 disabled:opacity-50 px-4 py-2 rounded text-white text-sm"
        >
          {done ? '✓ Section read' : 'Mark section as read'}
        </button>
        {done && <span className="text-sm text-neutral-400">Saved.</span>}
      </div>

      <div className="flex items-center justify-between gap-4">
        <div className="flex-1">
          {prevLink && (
            <a
              href={`/modules/${moduleSlug}/${prevLink.slug}`}
              className="inline-block text-sm text-neutral-400 hover:text-neutral-200"
            >
              ← {prevLink.title}
            </a>
          )}
        </div>
        <div className="flex-1 text-right">
          {isLast ? (
            <a
              href={`/modules/${moduleSlug}/quiz`}
              className="inline-block bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-white text-sm"
            >
              Take the quiz →
            </a>
          ) : nextLink ? (
            <a
              href={`/modules/${moduleSlug}/${nextLink.slug}`}
              className="inline-block text-sm text-neutral-300 hover:text-white"
            >
              Next: {nextLink.title} →
            </a>
          ) : null}
        </div>
      </div>
    </div>
  );
}
