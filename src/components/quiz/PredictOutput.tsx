import { useState } from 'react';
import type { PredictOutputQuestion, AnswerResult } from './types';
import { loadPy } from '../../lib/pyodide';

interface PredictOutputProps {
  question: PredictOutputQuestion;
  onAnswer: (result: AnswerResult) => void;
}

function normalize(text: string): string {
  const lines = text.split('\n').map((line) =>
    line.trim().replace(/\s+/g, ' ')
  );
  while (lines.length > 0 && lines[lines.length - 1] === '') {
    lines.pop();
  }
  return lines.join('\n');
}

export default function PredictOutput({
  question,
  onAnswer,
}: PredictOutputProps): JSX.Element {
  const [userAnswer, setUserAnswer] = useState<string>('');
  const [submitted, setSubmitted] = useState<boolean>(false);
  const [correct, setCorrect] = useState<boolean>(false);
  const [actualOutput, setActualOutput] = useState<string>('');
  const [running, setRunning] = useState<boolean>(false);

  const handleSubmit = async (): Promise<void> => {
    if (submitted) return;
    const normalizedUser = normalize(userAnswer);
    const isCorrect = question.accepted.some(
      (candidate) => normalize(candidate) === normalizedUser
    );
    setCorrect(isCorrect);
    setSubmitted(true);
    onAnswer({ questionId: question.id, correct: isCorrect });
    setRunning(true);
    try {
      const py = await loadPy();
      const result = await py.runCapture(question.code);
      setActualOutput(result.error ? `${result.output}\n[error] ${result.error}` : result.output);
    } catch (e) {
      setActualOutput(`[runtime error] ${(e as Error).message}`);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="rounded-lg border border-neutral-700 bg-neutral-950 p-4 text-neutral-100">
      <p className="mb-3 text-lg font-medium">Predict the output:</p>
      <pre className="overflow-x-auto rounded-lg border border-neutral-700 bg-neutral-900 p-4 font-mono text-sm text-neutral-100 whitespace-pre">
        {question.code}
      </pre>
      <label className="mt-4 block text-sm text-neutral-300">
        Your predicted output:
      </label>
      <textarea
        value={userAnswer}
        onChange={(e) => setUserAnswer(e.target.value)}
        disabled={submitted}
        rows={6}
        className="mt-1 font-mono text-sm bg-neutral-900 border border-neutral-700 rounded p-3 w-full text-neutral-100 disabled:opacity-60"
      />
      <button
        type="button"
        onClick={handleSubmit}
        disabled={submitted || userAnswer.length === 0}
        className="mt-3 bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-white disabled:opacity-40"
      >
        Submit
      </button>
      {submitted && (
        <div className="mt-4 space-y-3">
          <div
            className={`rounded-lg p-3 ${
              correct ? 'bg-green-700' : 'bg-red-700'
            } text-white`}
          >
            {correct ? 'Correct!' : 'Not quite.'}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <p className="text-sm text-neutral-400 mb-1">Your answer:</p>
              <pre className="rounded border border-neutral-700 bg-neutral-900 p-3 font-mono text-sm text-neutral-100 whitespace-pre-wrap">
                {userAnswer || '(empty)'}
              </pre>
            </div>
            <div>
              <p className="text-sm text-neutral-400 mb-1">Actual output:</p>
              <pre className="rounded border border-neutral-700 bg-neutral-900 p-3 font-mono text-sm text-neutral-100 whitespace-pre-wrap">
                {running ? 'Running...' : actualOutput || '(no output)'}
              </pre>
            </div>
          </div>
          {question.explanation && (
            <details className="rounded-lg border border-neutral-700 bg-neutral-900 p-3">
              <summary className="cursor-pointer text-neutral-200 font-medium">
                Explanation
              </summary>
              <p className="mt-2 text-neutral-300 whitespace-pre-wrap">
                {question.explanation}
              </p>
            </details>
          )}
        </div>
      )}
    </div>
  );
}
