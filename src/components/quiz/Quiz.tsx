import { useEffect, useState } from 'react';
import type { Question, AnswerResult } from './types';
import MCQ from './MCQ';
import PredictOutput from './PredictOutput';
import FixBug from './FixBug';
import Refactor from './Refactor';
import ShortAnswer from './ShortAnswer';
import { selectQuestions } from '../../lib/question-bank';
import {
  markModuleComplete,
  markQuestionSeen,
  markQuestionCorrect,
} from '../../lib/progress';

interface QuizProps {
  moduleId: string;
  bank: Question[];
  perAttempt?: number;
}

export default function Quiz({
  moduleId,
  bank,
  perAttempt = 5,
}: QuizProps): JSX.Element {
  const [questions, setQuestions] = useState<Question[]>([]);
  const [currentIndex, setCurrentIndex] = useState<number>(0);
  const [answers, setAnswers] = useState<Record<string, boolean>>({});
  const [attemptKey, setAttemptKey] = useState<number>(0);

  useEffect(() => {
    const picked = selectQuestions(moduleId, bank, perAttempt);
    setQuestions(picked);
    setCurrentIndex(0);
    setAnswers({});
  }, [moduleId, bank, perAttempt, attemptKey]);

  const current = questions[currentIndex];

  useEffect(() => {
    if (current) {
      markQuestionSeen(moduleId, current.id);
    }
  }, [moduleId, current]);

  const handleAnswer = (result: AnswerResult): void => {
    setAnswers((prev) => {
      if (prev[result.questionId] !== undefined) return prev;
      return { ...prev, [result.questionId]: result.correct };
    });
    if (result.correct) {
      markQuestionCorrect(moduleId, result.questionId);
    }
  };

  const allAnswered =
    questions.length > 0 &&
    questions.every((q) => answers[q.id] !== undefined);
  const score = Object.values(answers).filter(Boolean).length;
  const total = questions.length;
  const passed = total > 0 && score === total;

  useEffect(() => {
    if (allAnswered && passed) {
      markModuleComplete(moduleId);
    }
  }, [allAnswered, passed, moduleId]);

  const handleRetake = (): void => {
    setAttemptKey((k) => k + 1);
  };

  const goNext = (): void => {
    if (currentIndex < questions.length - 1) {
      setCurrentIndex((i) => i + 1);
    }
  };

  if (questions.length === 0) {
    return (
      <div className="rounded-lg border border-neutral-700 bg-neutral-950 p-4 text-neutral-300">
        Loading quiz...
      </div>
    );
  }

  if (allAnswered) {
    return (
      <div className="rounded-lg border border-neutral-700 bg-neutral-950 p-6 text-neutral-100 space-y-4">
        <h2 className="text-2xl font-semibold">Quiz complete</h2>
        <p className="text-lg">
          Score: <span className="font-mono">{score}</span> / {total}
        </p>
        {passed ? (
          <div className="rounded-lg bg-green-700 p-4 text-white">
            Pass (100% required) — Unlocking next module
          </div>
        ) : (
          <>
            <div className="rounded-lg bg-red-700 p-4 text-white">
              Not passing. 100% required to unlock the next module.
            </div>
            <button
              type="button"
              onClick={handleRetake}
              className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-white"
            >
              Retake
            </button>
          </>
        )}
      </div>
    );
  }

  const currentAnswered = answers[current.id] !== undefined;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between text-sm text-neutral-400">
        <span>
          Question {currentIndex + 1} of {total}
        </span>
        <span>Module: {moduleId}</span>
      </div>
      <div>
        {current.section && (
          <div className="mb-3 text-xs text-neutral-500">
            From{' '}
            <a
              href={`/modules/${moduleId}/${current.section}`}
              className="text-blue-400 hover:text-blue-300 underline"
            >
              §{current.sectionTitle ?? current.section}
            </a>
          </div>
        )}
        {renderQuestion(current, handleAnswer)}
      </div>
      <div className="flex justify-end">
        <button
          type="button"
          onClick={goNext}
          disabled={!currentAnswered || currentIndex >= total - 1}
          className="bg-blue-600 hover:bg-blue-500 px-4 py-2 rounded text-white disabled:opacity-40"
        >
          {currentIndex >= total - 1 ? 'Finish' : 'Next'}
        </button>
      </div>
    </div>
  );
}

function renderQuestion(
  q: Question,
  onAnswer: (r: AnswerResult) => void
): JSX.Element {
  switch (q.type) {
    case 'mcq':
      return <MCQ key={q.id} question={q} onAnswer={onAnswer} />;
    case 'predict-output':
      return <PredictOutput key={q.id} question={q} onAnswer={onAnswer} />;
    case 'fix-bug':
      return <FixBug key={q.id} question={q} onAnswer={onAnswer} />;
    case 'refactor':
      return <Refactor key={q.id} question={q} onAnswer={onAnswer} />;
    case 'short-answer':
      return <ShortAnswer key={q.id} question={q} onAnswer={onAnswer} />;
  }
}
