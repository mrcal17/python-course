import { useState } from 'react';
import type { ShortAnswerQuestion, AnswerResult } from './types';

interface ShortAnswerProps {
  question: ShortAnswerQuestion;
  onAnswer: (result: AnswerResult) => void;
}

type Score = 0 | 1 | 2;

export default function ShortAnswer({
  question,
  onAnswer,
}: ShortAnswerProps): JSX.Element {
  const [userAnswer, setUserAnswer] = useState<string>('');
  const [revealed, setRevealed] = useState<boolean>(false);
  const [score, setScore] = useState<Score | null>(null);
  const [submitted, setSubmitted] = useState<boolean>(false);

  const handleSubmit = (): void => {
    if (score === null || submitted) return;
    setSubmitted(true);
    onAnswer({ questionId: question.id, correct: score >= 1 });
  };

  return (
    <div className="rounded-lg border border-neutral-700 bg-neutral-950 p-4 text-neutral-100">
      <p className="mb-3 text-lg font-medium">{question.question}</p>
      <textarea
        value={userAnswer}
        onChange={(e) => setUserAnswer(e.target.value)}
        disabled={submitted}
        rows={5}
        placeholder="Type your answer here..."
        className="font-mono text-sm bg-neutral-900 border border-neutral-700 rounded p-3 w-full text-neutral-100 disabled:opacity-60"
      />
      {!revealed ? (
        <button
          type="button"
          onClick={() => setRevealed(true)}
          className="mt-3 bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-white"
        >
          Reveal reference answer
        </button>
      ) : (
        <div className="mt-4 space-y-3">
          <div className="rounded-lg border border-neutral-700 bg-neutral-900 p-3">
            <p className="text-sm text-neutral-400 mb-1">Reference answer:</p>
            <p className="text-neutral-100 whitespace-pre-wrap">{question.reference}</p>
          </div>
          <div>
            <p className="text-sm text-neutral-300 mb-2">Self-score:</p>
            <div className="flex flex-col gap-2">
              {[
                { val: 0 as Score, label: '0 — off-track' },
                { val: 1 as Score, label: '1 — partial' },
                { val: 2 as Score, label: '2 — fully correct' },
              ].map((opt) => (
                <label
                  key={opt.val}
                  className="flex items-center gap-3 rounded-lg border border-neutral-700 bg-neutral-900 p-2 cursor-pointer hover:bg-neutral-800"
                >
                  <input
                    type="radio"
                    name={`sa-${question.id}`}
                    value={opt.val}
                    checked={score === opt.val}
                    disabled={submitted}
                    onChange={() => setScore(opt.val)}
                  />
                  <span>{opt.label}</span>
                </label>
              ))}
            </div>
          </div>
          <button
            type="button"
            onClick={handleSubmit}
            disabled={score === null || submitted}
            className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-white disabled:opacity-40"
          >
            Submit self-score
          </button>
        </div>
      )}
      {submitted && question.explanation && (
        <details className="mt-4 rounded-lg border border-neutral-700 bg-neutral-900 p-3">
          <summary className="cursor-pointer text-neutral-200 font-medium">
            Explanation
          </summary>
          <p className="mt-2 text-neutral-300 whitespace-pre-wrap">
            {question.explanation}
          </p>
        </details>
      )}
    </div>
  );
}
