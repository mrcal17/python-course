import { useState, type KeyboardEvent } from 'react';
import type { RefactorQuestion, AnswerResult } from './types';
import { loadPy } from '../../lib/pyodide';

interface RefactorProps {
  question: RefactorQuestion;
  onAnswer: (result: AnswerResult) => void;
}

interface TestRun {
  passed: boolean;
  totalTests: number;
  passedCount: number;
  failedTests: { name: string; message: string }[];
  stdout: string;
}

export default function Refactor({ question, onAnswer }: RefactorProps): JSX.Element {
  const [code, setCode] = useState<string>(question.starter);
  const [running, setRunning] = useState<boolean>(false);
  const [result, setResult] = useState<TestRun | null>(null);
  const [answered, setAnswered] = useState<boolean>(false);
  const [skipped, setSkipped] = useState<boolean>(false);

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>): void => {
    if (e.key === 'Tab') {
      e.preventDefault();
      const target = e.currentTarget;
      const start = target.selectionStart;
      const end = target.selectionEnd;
      const next = code.substring(0, start) + '    ' + code.substring(end);
      setCode(next);
      requestAnimationFrame(() => {
        target.selectionStart = target.selectionEnd = start + 4;
      });
    }
  };

  const handleRun = async (): Promise<void> => {
    setRunning(true);
    try {
      const py = await loadPy();
      const r = await py.runTests(code, question.tests);
      const passedCount = r.totalTests - r.failedTests.length;
      const run: TestRun = {
        passed: r.passed,
        totalTests: r.totalTests,
        passedCount,
        failedTests: r.failedTests,
        stdout: r.stdout,
      };
      setResult(run);
      if (r.passed && !answered) {
        setAnswered(true);
        onAnswer({ questionId: question.id, correct: true });
      }
    } catch (e) {
      setResult({
        passed: false,
        totalTests: 0,
        passedCount: 0,
        failedTests: [{ name: 'runtime', message: (e as Error).message }],
        stdout: '',
      });
    } finally {
      setRunning(false);
    }
  };

  const handleSkip = (): void => {
    if (answered) return;
    setAnswered(true);
    setSkipped(true);
    onAnswer({ questionId: question.id, correct: false });
  };

  const showExplanation = (answered || skipped) && question.explanation;

  return (
    <div className="rounded-lg border border-neutral-700 bg-neutral-950 p-4 text-neutral-100">
      <p className="mb-2 text-lg font-medium">
        Refactor this to be more pythonic — tests must still pass
      </p>
      <p className="mb-3 text-neutral-300 whitespace-pre-wrap">{question.prompt}</p>
      <textarea
        value={code}
        onChange={(e) => setCode(e.target.value)}
        onKeyDown={handleKeyDown}
        spellCheck={false}
        className="font-mono text-sm bg-neutral-900 border border-neutral-700 rounded p-3 w-full min-h-[12rem] whitespace-pre text-neutral-100"
      />
      <div className="mt-3 flex flex-wrap gap-2">
        <button
          type="button"
          onClick={handleRun}
          disabled={running}
          className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-white disabled:opacity-40"
        >
          {running ? 'Running...' : 'Run tests'}
        </button>
        {!answered && (
          <button
            type="button"
            onClick={handleSkip}
            className="bg-neutral-700 hover:bg-neutral-600 px-4 py-2 rounded text-white"
          >
            I give up — skip
          </button>
        )}
      </div>
      {result && (
        <div className="mt-4 space-y-2">
          {result.passed ? (
            <div className="rounded-lg bg-green-700 p-3 text-white">
              All tests passed ({result.passedCount}/{result.totalTests})
            </div>
          ) : (
            <div className="rounded-lg bg-red-700 p-3 text-white">
              <p className="font-medium">
                {result.passedCount}/{result.totalTests} tests passed
              </p>
              <ul className="mt-2 list-disc list-inside space-y-1 text-sm">
                {result.failedTests.map((t, i) => (
                  <li key={i}>
                    <span className="font-mono">{t.name}</span>: {t.message}
                  </li>
                ))}
              </ul>
            </div>
          )}
          {result.stdout && (
            <pre className="rounded border border-neutral-700 bg-neutral-900 p-3 font-mono text-xs text-neutral-300 whitespace-pre-wrap">
              {result.stdout}
            </pre>
          )}
        </div>
      )}
      {skipped && (
        <div className="mt-3 rounded-lg bg-neutral-800 p-3 text-neutral-200">
          Skipped — this counts as incorrect for unlock progress.
        </div>
      )}
      {showExplanation && (
        <details className="mt-4 rounded-lg border border-neutral-700 bg-neutral-900 p-3" open>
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
